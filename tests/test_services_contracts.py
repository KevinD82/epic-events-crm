"""Tests d'intégration de la gestion des contrats (crm/services.py)."""

from decimal import Decimal

import pytest

from crm.permissions import PermissionDeniedError
from crm.services import NotFoundError, check_client, create_client, create_contract
from crm.validators import ValidationError


@pytest.fixture
def sample_client(db_session, make_employee):
    """Client de test, rattaché au commercial C001."""
    sales = make_employee("commercial", "C001")
    return create_client(
        db_session,
        sales,
        full_name="Kevin Casey",
        email="kevin@startup.io",
        phone="+678 123 456 78",
        company_name="Cool Startup LLC",
    )


# --- Création ---


def test_management_can_create_unsigned_contract(
    db_session, make_employee, sample_client
):
    manager = make_employee("gestion", "G001")
    contract = create_contract(
        db_session, manager, client_id=sample_client.id, total_amount="5 000,50"
    )
    assert contract.id is not None
    assert contract.total_amount == Decimal("5000.50")
    assert contract.remaining_amount == Decimal("5000.50")
    assert contract.is_signed is False
    assert contract.sales_contact is sample_client.sales_contact


def test_remaining_amount_can_be_provided(db_session, make_employee, sample_client):
    manager = make_employee("gestion", "G001")
    contract = create_contract(
        db_session,
        manager,
        client_id=sample_client.id,
        total_amount="5000",
        remaining_amount="1500",
    )
    assert contract.remaining_amount == Decimal("1500.00")


def test_remaining_amount_cannot_exceed_total(db_session, make_employee, sample_client):
    manager = make_employee("gestion", "G001")
    with pytest.raises(ValidationError, match="ne peut pas dépasser"):
        create_contract(
            db_session,
            manager,
            client_id=sample_client.id,
            total_amount="1000",
            remaining_amount="1500",
        )
    assert sample_client.contracts == []


def test_invalid_amount_is_refused(db_session, make_employee, sample_client):
    manager = make_employee("gestion", "G001")
    with pytest.raises(ValidationError, match="montant total"):
        create_contract(
            db_session, manager, client_id=sample_client.id, total_amount="abc"
        )


@pytest.mark.parametrize("department", ["commercial", "support"])
def test_other_departments_cannot_create_contract(
    db_session, make_employee, sample_client, department
):
    employee = make_employee(department, "E001")
    with pytest.raises(PermissionDeniedError):
        create_contract(
            db_session, employee, client_id=sample_client.id, total_amount="1000"
        )


def test_contract_for_unknown_client_is_refused(db_session, make_employee):
    manager = make_employee("gestion", "G001")
    with pytest.raises(NotFoundError, match="Client introuvable"):
        create_contract(db_session, manager, client_id=999999, total_amount="1000")


def test_check_client_returns_the_client(db_session, sample_client):
    assert check_client(db_session, f" {sample_client.id} ") is sample_client


@pytest.mark.parametrize("value", ["abc", "999999"])
def test_check_client_refuses_invalid_input(db_session, value):
    with pytest.raises(ValidationError):
        check_client(db_session, value)