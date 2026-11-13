"""Tests d'intégration de la création des événements (crm/services.py)."""

from datetime import datetime, timedelta

import pytest

from crm.permissions import PermissionDeniedError
from crm.services import (
    check_end_date,
    check_event_contract,
    check_start_date,
    create_client,
    create_contract,
    create_event,
    list_contracts_awaiting_event,
    update_contract,
)
from crm.validators import DATETIME_FORMAT, PARIS, ValidationError


def _in_days(days, hour=10):
    """Date saisie dans le nombre de jours donné, au format JJ/MM/AAAA HH:MM."""
    moment = datetime.now(PARIS) + timedelta(days=days)
    return moment.replace(hour=hour, minute=0).strftime(DATETIME_FORMAT)


@pytest.fixture
def sales(make_employee):
    """Commercial de test C001."""
    return make_employee("commercial", "C001")


@pytest.fixture
def signed_contract(db_session, make_employee, sales):
    """Contrat signé d'un client du commercial C001, encore sans événement."""
    client = create_client(
        db_session,
        sales,
        full_name="Kevin Casey",
        email="kevin@startup.io",
        phone="+678 123 456 78",
        company_name="Cool Startup LLC",
    )
    manager = make_employee("gestion", "G001")
    contract = create_contract(
        db_session, manager, client_id=client.id, total_amount="5000"
    )
    update_contract(db_session, manager, contract.id, is_signed=True)
    return contract


def _create(session, employee, contract, **changes):
    """Crée un événement de test ; les arguments nommés remplacent les valeurs."""
    values = {
        "contract_id": contract.id,
        "name": "Mariage Casey",
        "start_date": _in_days(30, hour=14),
        "end_date": _in_days(30, hour=23),
        "location": "Lille",
        "attendees": "75",
        "notes": "Prévoir un DJ",
    }
    values.update(changes)
    return create_event(session, employee, **values)


# --- Création ---


def test_sales_can_create_event_for_signed_contract(
    db_session, sales, signed_contract
):
    event = _create(db_session, sales, signed_contract)
    assert event.id is not None
    assert event.contract is signed_contract
    assert signed_contract.event is event
    assert event.support_contact is None
    assert event.name == "Mariage Casey"
    assert event.end_date > event.start_date
    assert event.attendees == 75
    assert event.notes == "Prévoir un DJ"


@pytest.mark.parametrize("notes", [None, "   "])
def test_notes_are_optional(db_session, sales, signed_contract, notes):
    event = _create(db_session, sales, signed_contract, notes=notes)
    assert event.notes is None


@pytest.mark.parametrize("department", ["gestion", "support"])
def test_other_departments_cannot_create_event(
    db_session, make_employee, signed_contract, department
):
    employee = make_employee(department, "E001")
    with pytest.raises(PermissionDeniedError):
        _create(db_session, employee, signed_contract)


def test_contract_of_another_sales_is_refused(
    db_session, make_employee, signed_contract
):
    colleague = make_employee("commercial", "C002")
    with pytest.raises(ValidationError, match="vos clients"):
        _create(db_session, colleague, signed_contract)
    assert signed_contract.event is None


def test_unsigned_contract_is_refused(
    db_session, make_employee, sales, signed_contract
):
    manager = make_employee("gestion", "G002")
    update_contract(db_session, manager, signed_contract.id, is_signed=False)
    with pytest.raises(ValidationError, match="pas encore signé"):
        _create(db_session, sales, signed_contract)


def test_contract_with_event_is_refused(db_session, sales, signed_contract):
    _create(db_session, sales, signed_contract)
    with pytest.raises(ValidationError, match="déjà un événement"):
        _create(db_session, sales, signed_contract)


def test_unknown_contract_is_refused(db_session, sales, signed_contract):
    with pytest.raises(ValidationError, match="Contrat introuvable"):
        _create(db_session, sales, signed_contract, contract_id=999999)


def test_start_date_must_be_in_the_future(db_session, sales, signed_contract):
    with pytest.raises(ValidationError, match="dans le futur"):
        _create(db_session, sales, signed_contract, start_date="01/01/2020 10:00")
    assert signed_contract.event is None


def test_end_date_cannot_precede_start_date(db_session, sales, signed_contract):
    with pytest.raises(ValidationError, match="précéder"):
        _create(db_session, sales, signed_contract, end_date=_in_days(30, hour=9))
    assert signed_contract.event is None


@pytest.mark.parametrize(
    "field, value, message",
    [
        ("name", "   ", "nom de l'événement"),
        ("location", "", "lieu"),
        ("attendees", "0", "participants"),
    ],
)
def test_invalid_fields_are_refused(
    db_session, sales, signed_contract, field, value, message
):
    with pytest.raises(ValidationError, match=message):
        _create(db_session, sales, signed_contract, **{field: value})
    assert signed_contract.event is None


# --- Vérifications à la saisie ---


def test_check_event_contract_returns_the_contract(
    db_session, sales, signed_contract
):
    contract = check_event_contract(db_session, sales, f" {signed_contract.id} ")
    assert contract is signed_contract


def test_check_event_contract_refuses_invalid_input(db_session, sales):
    with pytest.raises(ValidationError, match="Identifiant invalide"):
        check_event_contract(db_session, sales, "abc")


def test_contracts_awaiting_event_are_listed_for_their_sales_contact(
    db_session, make_employee, sales, signed_contract
):
    manager = make_employee("gestion", "G002")
    colleague = make_employee("commercial", "C002")
    create_contract(
        db_session, manager, client_id=signed_contract.client_id, total_amount="100"
    )
    assert list_contracts_awaiting_event(db_session, sales) == [signed_contract]
    assert list_contracts_awaiting_event(db_session, colleague) == []
    _create(db_session, sales, signed_contract)
    assert list_contracts_awaiting_event(db_session, sales) == []


def test_management_cannot_list_contracts_awaiting_event(db_session, make_employee):
    manager = make_employee("gestion", "G001")
    with pytest.raises(PermissionDeniedError):
        list_contracts_awaiting_event(db_session, manager)


def test_dates_use_paris_time_and_end_may_equal_start():
    start = check_start_date(_in_days(10))
    assert start.tzinfo is PARIS
    assert check_end_date(_in_days(10), start) == start