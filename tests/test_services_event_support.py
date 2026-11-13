"""Tests d'intégration de l'attribution d'un support (crm/services.py)."""

from datetime import datetime, timedelta

import pytest

from crm.permissions import PermissionDeniedError
from crm.services import (
    NotFoundError,
    assign_support,
    check_support_contact,
    create_client,
    create_contract,
    create_event,
    get_event_to_assign,
    list_support_employees,
    update_contract,
)
from crm.validators import DATETIME_FORMAT, PARIS, ValidationError


@pytest.fixture
def manager(make_employee):
    """Gestionnaire de test G001."""
    return make_employee("gestion", "G001")


@pytest.fixture
def event(db_session, make_employee, manager):
    """Événement de test sans support, créé par le commercial C001."""
    sales = make_employee("commercial", "C001")
    client = create_client(
        db_session,
        sales,
        full_name="Kevin Casey",
        email="kevin@startup.io",
        phone="+678 123 456 78",
        company_name="Cool Startup LLC",
    )
    contract = create_contract(
        db_session, manager, client_id=client.id, total_amount="5000"
    )
    update_contract(db_session, manager, contract.id, is_signed=True)
    start = datetime.now(PARIS) + timedelta(days=30)
    return create_event(
        db_session,
        sales,
        contract_id=contract.id,
        name="Mariage Casey",
        start_date=start.strftime(DATETIME_FORMAT),
        end_date=(start + timedelta(hours=8)).strftime(DATETIME_FORMAT),
        location="Lille",
        attendees="75",
    )


# --- Attribution ---


def test_management_can_assign_support(db_session, make_employee, manager, event):
    support = make_employee("support", "S001")
    assign_support(db_session, manager, event.id, support.id)
    assert event.support_contact is support
    assert event in support.supported_events


def test_management_can_change_support(db_session, make_employee, manager, event):
    first = make_employee("support", "S001")
    second = make_employee("support", "S002")
    assign_support(db_session, manager, event.id, first.id)
    assign_support(db_session, manager, event.id, second.id)
    assert event.support_contact is second


@pytest.mark.parametrize("department", ["commercial", "support"])
def test_other_departments_cannot_assign_support(
    db_session, make_employee, event, department
):
    support = make_employee("support", "S001")
    employee = make_employee(department, "E001")
    with pytest.raises(PermissionDeniedError):
        assign_support(db_session, employee, event.id, support.id)
    assert event.support_contact is None


def test_unknown_event_is_not_found(db_session, manager):
    with pytest.raises(NotFoundError, match="Événement introuvable"):
        get_event_to_assign(db_session, manager, 999999)


@pytest.mark.parametrize("department", ["gestion", "commercial"])
def test_only_support_employees_can_be_assigned(
    db_session, make_employee, manager, event, department
):
    employee = make_employee(department, "E001")
    with pytest.raises(ValidationError, match="support"):
        assign_support(db_session, manager, event.id, employee.id)
    assert event.support_contact is None


def test_unknown_support_is_refused(db_session, manager, event):
    with pytest.raises(ValidationError, match="support"):
        assign_support(db_session, manager, event.id, 999999)


# --- Vérifications à la saisie ---


def test_check_support_contact_returns_the_employee(db_session, make_employee):
    support = make_employee("support", "S001")
    assert check_support_contact(db_session, f" {support.id} ") is support


def test_check_support_contact_refuses_invalid_input(db_session):
    with pytest.raises(ValidationError, match="Identifiant invalide"):
        check_support_contact(db_session, "abc")


def test_list_support_employees_returns_only_support(
    db_session, make_employee, manager
):
    second = make_employee("support", "S002")
    first = make_employee("support", "S001")
    make_employee("commercial", "C002")
    assert list_support_employees(db_session, manager) == [first, second]


def test_list_support_employees_is_reserved_to_management(
    db_session, make_employee
):
    support = make_employee("support", "S001")
    with pytest.raises(PermissionDeniedError):
        list_support_employees(db_session, support)