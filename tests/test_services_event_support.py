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
    get_event_to_update,
    list_support_employees,
    update_contract,
    update_event,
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



# --- Modification des événements ---


def test_support_can_access_own_event(
    db_session, make_employee, manager, event
):
    """Un support peut accéder à un événement qui lui est attribué."""
    support = make_employee("support", "S001")
    assign_support(db_session, manager, event.id, support.id)

    result = get_event_to_update(db_session, support, event.id)

    assert result is event



def test_support_cannot_access_colleague_event(
    db_session, make_employee, manager, event
):
    """Un support ne peut pas modifier l'événement d'un collègue."""
    alienor = make_employee("support", "S001")
    kate = make_employee("support", "S002")

    assign_support(db_session, manager, event.id, alienor.id)

    with pytest.raises(PermissionDeniedError):
        get_event_to_update(db_session, kate, event.id)

    assert event.support_contact is alienor


def test_manager_cannot_update_event(db_session, manager, event):
    """La gestion ne peut pas modifier le contenu d'un événement."""
    with pytest.raises(PermissionDeniedError):
        get_event_to_update(db_session, manager, event.id)


def test_support_cannot_update_unknown_event(
    db_session, make_employee
):
    """Un événement inexistant déclenche une erreur explicite."""
    support = make_employee("support", "S001")

    with pytest.raises(NotFoundError, match="Événement introuvable"):
        get_event_to_update(db_session, support, 999999)


def test_support_can_update_event_location(
    db_session, make_employee, manager, event
):
    """Un support peut modifier le lieu de son événement."""
    support = make_employee("support", "S001")
    assign_support(db_session, manager, event.id, support.id)

    original_name = event.name
    original_start = event.start_date
    original_end = event.end_date

    result = update_event(
        db_session,
        support,
        event.id,
        location="Paris",
    )

    assert result.location == "Paris"
    assert result.name == original_name
    assert result.start_date == original_start
    assert result.end_date == original_end


def test_update_event_is_all_or_nothing(
    db_session, make_employee, manager, event
):
    """Une donnée invalide empêche toutes les modifications."""
    support = make_employee("support", "S001")
    assign_support(db_session, manager, event.id, support.id)

    original_location = event.location
    original_name = event.name

    with pytest.raises(ValidationError):
        update_event(
            db_session,
            support,
            event.id,
            name="",
            location="Paris",
        )

    db_session.refresh(event)

    assert event.location == original_location
    assert event.name == original_name


def test_support_can_update_event_end_date(
    db_session, make_employee, manager, event
):
    """Le support peut modifier la fin sans changer le début."""
    support = make_employee("support", "S001")
    assign_support(db_session, manager, event.id, support.id)

    original_start = event.start_date
    new_end = event.end_date + timedelta(days=1)

    result = update_event(
        db_session,
        support,
        event.id,
        end_date=new_end.strftime(DATETIME_FORMAT),
    )

    assert result.end_date == new_end
    assert result.start_date == original_start


def test_update_past_event_end_date(
    db_session, make_employee, manager, event
):
    """La fin d'un événement commencé peut être corrigée."""
    support = make_employee("support", "S001")
    assign_support(db_session, manager, event.id, support.id)

    # Simule un événement commencé hier.
    past_start = datetime.now(PARIS).replace(
    second=0, microsecond=0
) - timedelta(days=1)
    event.start_date = past_start
    event.end_date = past_start + timedelta(days=2)
    db_session.commit()

    original_start = event.start_date
    new_end = original_start + timedelta(days=3)

    result = update_event(
        db_session,
        support,
        event.id,
        end_date=new_end.strftime(DATETIME_FORMAT),
    )

    assert result.start_date == original_start
    assert result.end_date == new_end


def test_support_can_clear_event_notes(
    db_session, make_employee, manager, event
):
    """Le support peut effacer les notes avec un tiret."""
    support = make_employee("support", "S001")
    assign_support(db_session, manager, event.id, support.id)

    event.notes = "Informations importantes"
    db_session.commit()

    result = update_event(
        db_session,
        support,
        event.id,
        notes="-",
    )

    assert result.notes is None

    db_session.refresh(event)
    assert event.notes is None


def test_update_event_refuses_other_support(
    db_session, make_employee, manager, event
):
    """Un support ne peut pas modifier l'événement d'un collègue."""
    alienor = make_employee("support", "S001")
    kate = make_employee("support", "S002")

    assign_support(db_session, manager, event.id, alienor.id)
    original_location = event.location

    with pytest.raises(PermissionDeniedError):
        update_event(
            db_session,
            kate,
            event.id,
            location="Paris",
        )

    db_session.refresh(event)
    assert event.location == original_location


def test_update_event_refuses_invalid_dates(
    db_session, make_employee, manager, event
):
    """La date de fin ne peut pas précéder la date de début."""
    support = make_employee("support", "S001")
    assign_support(db_session, manager, event.id, support.id)

    original_end = event.end_date
    invalid_end = event.start_date - timedelta(days=1)

    with pytest.raises(ValidationError):
        update_event(
            db_session,
            support,
            event.id,
            end_date=invalid_end.strftime(DATETIME_FORMAT),
        )

    db_session.refresh(event)
    assert event.end_date == original_end
