"""Tests d'intégration de la suppression et du changement de rôle des collaborateurs."""

from datetime import datetime, timezone
from decimal import Decimal

import pytest
from sqlalchemy import select

from crm.models import Client, Contract, Employee, Event
from crm.permissions import PermissionDeniedError
from crm.services import (
    PLACEHOLDER_NUMBER,
    NotFoundError,
    delete_employee,
    ensure_placeholder_employee,
    update_employee,
)


def _add_client(session, sales_contact, email):
    """Client de test rattaché au commercial donné."""
    client = Client(
        full_name="Client Test",
        email=email,
        phone="+33 6 00 00 00 00",
        company_name="Test SAS",
        sales_contact=sales_contact,
    )
    session.add(client)
    session.flush()
    return client


def _add_event(session, client, support_contact):
    """Événement de test, sur un contrat signé du client donné."""
    contract = Contract(
        client=client,
        total_amount=Decimal("100.00"),
        remaining_amount=Decimal("0.00"),
        is_signed=True,
    )
    event = Event(
        name="Événement Test",
        contract=contract,
        support_contact=support_contact,
        start_date=datetime(2027, 1, 1, 10, 0, tzinfo=timezone.utc),
        end_date=datetime(2027, 1, 1, 18, 0, tzinfo=timezone.utc),
        location="Lille",
        attendees=10,
    )
    session.add_all([contract, event])
    session.flush()
    return event


def _placeholder_exists(session):
    query = select(Employee).where(Employee.employee_number == PLACEHOLDER_NUMBER)
    return session.scalar(query) is not None


def test_deleting_sales_moves_clients_to_placeholder(db_session, make_employee):
    manager = make_employee("gestion", "G001")
    sales = make_employee("commercial", "C001")
    sales_id = sales.id
    first = _add_client(db_session, sales, "premier@test.fr")
    second = _add_client(db_session, sales, "second@test.fr")

    assert delete_employee(db_session, manager, sales_id) == (2, 0)
    assert first.sales_contact.employee_number == PLACEHOLDER_NUMBER
    assert second.sales_contact.employee_number == PLACEHOLDER_NUMBER
    assert db_session.get(Employee, sales_id) is None


def test_deleting_support_unassigns_events(db_session, make_employee):
    manager = make_employee("gestion", "G001")
    sales = make_employee("commercial", "C001")
    support = make_employee("support", "S001")
    event = _add_event(db_session, _add_client(db_session, sales, "c@test.fr"), support)

    assert delete_employee(db_session, manager, support.id) == (0, 1)
    assert event.support_contact is None


def test_employee_without_clients_does_not_create_placeholder(db_session, make_employee):
    manager = make_employee("gestion", "G001")
    support = make_employee("support", "S001")
    assert delete_employee(db_session, manager, support.id) == (0, 0)
    assert not _placeholder_exists(db_session)


def test_manager_can_delete_another_manager(db_session, make_employee):
    manager = make_employee("gestion", "G001")
    other_manager = make_employee("gestion", "G002")
    other_id = other_manager.id
    delete_employee(db_session, manager, other_id)
    assert db_session.get(Employee, other_id) is None


def test_manager_cannot_delete_himself(db_session, make_employee):
    manager = make_employee("gestion", "G001")
    with pytest.raises(PermissionDeniedError, match="vous-même"):
        delete_employee(db_session, manager, manager.id)


def test_placeholder_cannot_be_deleted(db_session, make_employee):
    manager = make_employee("gestion", "G001")
    placeholder = ensure_placeholder_employee(db_session)
    with pytest.raises(PermissionDeniedError, match="temporaire"):
        delete_employee(db_session, manager, placeholder.id)


def test_unknown_employee_cannot_be_deleted(db_session, make_employee):
    manager = make_employee("gestion", "G001")
    with pytest.raises(NotFoundError):
        delete_employee(db_session, manager, 999999)


@pytest.mark.parametrize("department", ["commercial", "support"])
def test_other_departments_cannot_delete(db_session, make_employee, department):
    employee = make_employee(department, "E001")
    target = make_employee("support", "S001")
    with pytest.raises(PermissionDeniedError):
        delete_employee(db_session, employee, target.id)


# --- Changement de rôle ---


def test_sales_leaving_sales_moves_clients_to_placeholder(db_session, make_employee):
    manager = make_employee("gestion", "G001")
    sales = make_employee("commercial", "C001")
    client = _add_client(db_session, sales, "client@test.fr")
    _, moved, freed = update_employee(
        db_session, manager, sales.id, department_name="support"
    )
    assert (moved, freed) == (1, 0)
    assert client.sales_contact.employee_number == PLACEHOLDER_NUMBER


def test_support_leaving_support_unassigns_events(db_session, make_employee):
    manager = make_employee("gestion", "G001")
    sales = make_employee("commercial", "C001")
    support = make_employee("support", "S001")
    event = _add_event(db_session, _add_client(db_session, sales, "c@test.fr"), support)
    _, moved, freed = update_employee(
        db_session, manager, support.id, department_name="gestion"
    )
    assert (moved, freed) == (0, 1)
    assert event.support_contact is None


def test_other_changes_keep_clients(db_session, make_employee):
    manager = make_employee("gestion", "G001")
    sales = make_employee("commercial", "C001")
    client = _add_client(db_session, sales, "client@test.fr")
    _, moved, freed = update_employee(db_session, manager, sales.id, full_name="Bill")
    assert (moved, freed) == (0, 0)
    assert client.sales_contact is sales