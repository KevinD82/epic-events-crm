"""Tests d'intégration de la gestion des contrats (crm/services.py)."""

from datetime import datetime, timezone
from decimal import Decimal

import pytest

from crm.models import Event
from crm.permissions import PermissionDeniedError
from crm.services import (
    NotFoundError,
    check_client,
    create_client,
    create_contract,
    update_contract,
)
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


# --- Modification ---


def _new_contract(session, manager, client, total="5000", remaining="3000"):
    """Contrat de test non signé, créé par la gestion."""
    return create_contract(
        session,
        manager,
        client_id=client.id,
        total_amount=total,
        remaining_amount=remaining,
    )


def _add_event(session, contract):
    """Événement de test rattaché au contrat donné."""
    event = Event(
        name="Événement Test",
        contract=contract,
        start_date=datetime(2027, 1, 1, 10, 0, tzinfo=timezone.utc),
        end_date=datetime(2027, 1, 1, 18, 0, tzinfo=timezone.utc),
        location="Lille",
        attendees=10,
    )
    session.add(event)
    session.flush()
    return event


def _other_client(session, sales_contact):
    """Second client de test, rattaché au commercial donné."""
    return create_client(
        session,
        sales_contact,
        full_name="Autre Client",
        email="autre@client.fr",
        phone="+33 6 00 00 00 00",
        company_name="Autre SAS",
    )


def test_management_can_sign_and_update_amounts(db_session, make_employee, sample_client):
    manager = make_employee("gestion", "G001")
    contract = _new_contract(db_session, manager, sample_client)
    update_contract(
        db_session, manager, contract.id, remaining_amount="1000", is_signed=True
    )
    assert contract.is_signed is True
    assert contract.remaining_amount == Decimal("1000.00")
    assert contract.total_amount == Decimal("5000.00")


def test_sales_can_update_contract_of_own_client(
    db_session, make_employee, sample_client
):
    manager = make_employee("gestion", "G001")
    contract = _new_contract(db_session, manager, sample_client)
    update_contract(
        db_session, sample_client.sales_contact, contract.id, is_signed=True
    )
    assert contract.is_signed is True


def test_sales_cannot_update_contract_of_another_client(
    db_session, make_employee, sample_client
):
    manager = make_employee("gestion", "G001")
    colleague = make_employee("commercial", "C002")
    contract = _new_contract(db_session, manager, sample_client)
    with pytest.raises(PermissionDeniedError, match="contrats de vos clients"):
        update_contract(db_session, colleague, contract.id, is_signed=True)
    assert contract.is_signed is False


def test_support_cannot_update_contract(db_session, make_employee, sample_client):
    manager = make_employee("gestion", "G001")
    support = make_employee("support", "S001")
    contract = _new_contract(db_session, manager, sample_client)
    with pytest.raises(PermissionDeniedError):
        update_contract(db_session, support, contract.id, is_signed=True)


def test_unknown_contract_is_not_found(db_session, make_employee):
    manager = make_employee("gestion", "G001")
    with pytest.raises(NotFoundError, match="Contrat introuvable"):
        update_contract(db_session, manager, 999999, is_signed=True)


def test_total_cannot_go_below_remaining(db_session, make_employee, sample_client):
    manager = make_employee("gestion", "G001")
    contract = _new_contract(db_session, manager, sample_client)
    with pytest.raises(ValidationError, match="ne peut pas dépasser"):
        update_contract(db_session, manager, contract.id, total_amount="2000")
    assert contract.total_amount == Decimal("5000.00")


def test_contract_with_event_must_stay_signed(db_session, make_employee, sample_client):
    manager = make_employee("gestion", "G001")
    contract = _new_contract(db_session, manager, sample_client)
    update_contract(db_session, manager, contract.id, is_signed=True)
    _add_event(db_session, contract)
    with pytest.raises(ValidationError, match="rester signé"):
        update_contract(db_session, manager, contract.id, is_signed=False)


def test_management_can_change_client(db_session, make_employee, sample_client):
    manager = make_employee("gestion", "G001")
    other = _other_client(db_session, make_employee("commercial", "C002"))
    contract = _new_contract(db_session, manager, sample_client)
    update_contract(db_session, manager, contract.id, client_id=other.id)
    assert contract.client is other


def test_client_of_contract_with_event_cannot_change(
    db_session, make_employee, sample_client
):
    manager = make_employee("gestion", "G001")
    other = _other_client(db_session, sample_client.sales_contact)
    contract = _new_contract(db_session, manager, sample_client)
    update_contract(db_session, manager, contract.id, is_signed=True)
    _add_event(db_session, contract)
    with pytest.raises(ValidationError, match="client ne peut plus changer"):
        update_contract(db_session, manager, contract.id, client_id=other.id)


def test_new_client_must_exist(db_session, make_employee, sample_client):
    manager = make_employee("gestion", "G001")
    contract = _new_contract(db_session, manager, sample_client)
    with pytest.raises(NotFoundError, match="Client introuvable"):
        update_contract(db_session, manager, contract.id, client_id=999999)


def test_sales_cannot_move_contract_to_a_colleague_client(
    db_session, make_employee, sample_client
):
    manager = make_employee("gestion", "G001")
    other = _other_client(db_session, make_employee("commercial", "C002"))
    contract = _new_contract(db_session, manager, sample_client)
    with pytest.raises(PermissionDeniedError, match="vos propres clients"):
        update_contract(
            db_session, sample_client.sales_contact, contract.id, client_id=other.id
        )
    assert contract.client is sample_client