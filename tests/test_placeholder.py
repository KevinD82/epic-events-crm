"""Tests d'intégration du collaborateur temporaire (crm/services.py)."""

import pytest

from crm.auth import AuthenticationError, authenticate
from crm.permissions import PermissionDeniedError
from crm.services import (
    PLACEHOLDER_EMAIL,
    check_employee_email_available,
    check_employee_number_available,
    ensure_placeholder_employee,
    update_employee,
)
from crm.validators import ValidationError


def test_placeholder_is_created_once_in_sales(db_session, departments):
    first = ensure_placeholder_employee(db_session)
    second = ensure_placeholder_employee(db_session)
    assert first is second
    assert first.department.name == "commercial"


def test_placeholder_can_never_log_in(db_session, departments):
    ensure_placeholder_employee(db_session)
    with pytest.raises(AuthenticationError):
        authenticate(db_session, PLACEHOLDER_EMAIL, "N'importe quel mot de passe 1!")


@pytest.mark.parametrize(
    "check, value",
    [
        (check_employee_number_available, "C000"),
        (check_employee_number_available, "c000"),
        (check_employee_email_available, "Reattribution@EpicEvents.fr"),
    ],
)
def test_placeholder_number_and_email_are_reserved(db_session, check, value):
    with pytest.raises(ValidationError, match="réservé"):
        check(db_session, value)


def test_placeholder_cannot_be_updated(db_session, make_employee):
    manager = make_employee("gestion", "G001")
    placeholder = ensure_placeholder_employee(db_session)
    with pytest.raises(PermissionDeniedError, match="temporaire"):
        update_employee(db_session, manager, placeholder.id, department_name="support")