"""Tests d'intégration du repository (crm/repositories.py + base de test)."""

from datetime import datetime, timezone
from decimal import Decimal

import pytest

from crm.models import Client, Contract, Event
from crm.repositories import get_all_clients, get_all_contracts, get_all_events


@pytest.fixture
def sample_data(db_session, make_employee):
    """Deux clients, deux contrats et deux événements enregistrés en base de test."""
    sales = make_employee("commercial", "C001")
    support = make_employee("support", "S001")
    zoe = Client(
        full_name="Zoé Durand",
        email="zoe.durand@test.fr",
        phone="+33 6 00 00 00 01",
        company_name="Durand SARL",
        sales_contact=sales,
    )
    alice = Client(
        full_name="Alice Martin",
        email="alice.martin@test.fr",
        phone="+33 6 00 00 00 02",
        company_name="Martin SAS",
        sales_contact=sales,
    )
    zoe_contract = Contract(
        client=zoe,
        total_amount=Decimal("1000.00"),
        remaining_amount=Decimal("0.00"),
        is_signed=True,
    )
    alice_contract = Contract(
        client=alice,
        total_amount=Decimal("2000.00"),
        remaining_amount=Decimal("500.00"),
        is_signed=True,
    )
    late_event = Event(
        name="Événement de septembre",
        contract=zoe_contract,
        support_contact=support,
        start_date=datetime(2027, 9, 1, 10, 0, tzinfo=timezone.utc),
        end_date=datetime(2027, 9, 1, 18, 0, tzinfo=timezone.utc),
        location="Lille",
        attendees=50,
    )
    early_event = Event(
        name="Événement de mars",
        contract=alice_contract,
        support_contact=None,
        start_date=datetime(2027, 3, 1, 10, 0, tzinfo=timezone.utc),
        end_date=datetime(2027, 3, 1, 18, 0, tzinfo=timezone.utc),
        location="Paris",
        attendees=20,
    )
    db_session.add_all(
        [zoe, alice, zoe_contract, alice_contract, late_event, early_event]
    )
    db_session.flush()


@pytest.mark.parametrize(
    "get_all", [get_all_clients, get_all_contracts, get_all_events]
)
def test_empty_database_returns_empty_list(db_session, get_all):
    assert get_all(db_session) == []


def test_clients_are_sorted_by_name(db_session, sample_data):
    names = [client.full_name for client in get_all_clients(db_session)]
    assert names == ["Alice Martin", "Zoé Durand"]


def test_contracts_are_sorted_by_creation_with_their_client(db_session, sample_data):
    contracts = get_all_contracts(db_session)
    assert [contract.client.full_name for contract in contracts] == [
        "Zoé Durand",
        "Alice Martin",
    ]


def test_events_are_sorted_by_start_date(db_session, sample_data):
    names = [event.name for event in get_all_events(db_session)]
    assert names == ["Événement de mars", "Événement de septembre"]