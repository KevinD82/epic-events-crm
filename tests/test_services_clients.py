"""Tests d'intégration de la gestion des clients (crm/services.py)."""

import pytest

from crm.permissions import PermissionDeniedError
from crm.services import (
    NotFoundError,
    check_client_email_available,
    create_client,
    update_client,
)
from crm.validators import ValidationError

NEW_CLIENT = {
    "full_name": "Kevin Casey",
    "email": "Kevin@Startup.io",
    "phone": "+678 123 456 78",
    "company_name": "Cool Startup LLC",
}


# --- Création ---


def test_sales_can_create_client_attached_to_himself(db_session, make_employee):
    sales = make_employee("commercial", "C001")
    client = create_client(db_session, sales, **NEW_CLIENT)
    assert client.id is not None
    assert client.sales_contact is sales
    assert client.email == "kevin@startup.io"
    assert client.created_at is not None


@pytest.mark.parametrize("department", ["gestion", "support"])
def test_other_departments_cannot_create_client(db_session, make_employee, department):
    employee = make_employee(department, "E001")
    with pytest.raises(PermissionDeniedError):
        create_client(db_session, employee, **NEW_CLIENT)


def test_duplicate_client_email_is_refused(db_session, make_employee):
    sales = make_employee("commercial", "C001")
    create_client(db_session, sales, **NEW_CLIENT)
    with pytest.raises(ValidationError, match="autre client"):
        create_client(db_session, sales, **{**NEW_CLIENT, "full_name": "Autre Nom"})


@pytest.mark.parametrize(
    "field, value, message",
    [
        ("full_name", "   ", "obligatoire"),
        ("email", "pas-un-email", "invalide"),
        ("phone", "abc", "téléphone invalide"),
        ("company_name", "", "entreprise"),
    ],
)
def test_invalid_client_data_is_refused(
    db_session, make_employee, field, value, message
):
    sales = make_employee("commercial", "C001")
    with pytest.raises(ValidationError, match=message):
        create_client(db_session, sales, **{**NEW_CLIENT, field: value})
    assert sales.clients == []


def test_own_client_email_is_not_a_duplicate(db_session, make_employee):
    sales = make_employee("commercial", "C001")
    client = create_client(db_session, sales, **NEW_CLIENT)
    check_client_email_available(db_session, "kevin@startup.io", exclude_id=client.id)


def test_client_email_of_another_client_is_refused(db_session, make_employee):
    sales = make_employee("commercial", "C001")
    create_client(db_session, sales, **NEW_CLIENT)
    other = create_client(
        db_session, sales, **{**NEW_CLIENT, "email": "autre@startup.io"}
    )
    with pytest.raises(ValidationError, match="autre client"):
        check_client_email_available(db_session, "kevin@startup.io", exclude_id=other.id)


# --- Modification ---


def test_sales_can_update_own_client(db_session, make_employee):
    sales = make_employee("commercial", "C001")
    client = create_client(db_session, sales, **NEW_CLIENT)
    update_client(db_session, sales, client.id, phone=" 03.20.00.00.00 ")
    assert client.phone == "03.20.00.00.00"
    assert client.full_name == "Kevin Casey"
    assert client.email == "kevin@startup.io"


def test_sales_cannot_update_client_of_a_colleague(db_session, make_employee):
    owner = make_employee("commercial", "C001")
    colleague = make_employee("commercial", "C002")
    client = create_client(db_session, owner, **NEW_CLIENT)
    with pytest.raises(PermissionDeniedError, match="propres clients"):
        update_client(db_session, colleague, client.id, full_name="Pirate")
    assert client.full_name == "Kevin Casey"


@pytest.mark.parametrize("department", ["gestion", "support"])
def test_other_departments_cannot_update_client(db_session, make_employee, department):
    sales = make_employee("commercial", "C001")
    employee = make_employee(department, "E001")
    client = create_client(db_session, sales, **NEW_CLIENT)
    with pytest.raises(PermissionDeniedError):
        update_client(db_session, employee, client.id, full_name="Pirate")


def test_unknown_client_is_not_found(db_session, make_employee):
    sales = make_employee("commercial", "C001")
    with pytest.raises(NotFoundError, match="Client introuvable"):
        update_client(db_session, sales, 999999, full_name="Personne")


def test_invalid_field_leaves_client_unchanged(db_session, make_employee):
    sales = make_employee("commercial", "C001")
    client = create_client(db_session, sales, **NEW_CLIENT)
    create_client(db_session, sales, **{**NEW_CLIENT, "email": "autre@startup.io"})
    with pytest.raises(ValidationError, match="autre client"):
        update_client(
            db_session,
            sales,
            client.id,
            full_name="Nouveau Nom",
            email="autre@startup.io",
        )
    assert client.full_name == "Kevin Casey"