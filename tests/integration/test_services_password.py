
"""Tests d'intégration du changement de mot de passe."""

import pytest

from crm.security import verify_password
from crm.services import change_password
from crm.validators import ValidationError
from tests.conftest import TEST_PASSWORD

NEW_PASSWORD = "NouveauSecret2026!"


def test_change_password_success(db_session, make_employee):
    """Un collaborateur peut changer son mot de passe."""
    employee = make_employee("support", "S001")

    change_password(
        db_session, employee, TEST_PASSWORD, NEW_PASSWORD
    )

    db_session.refresh(employee)
    assert verify_password(employee.password_hash, NEW_PASSWORD)
    assert not verify_password(employee.password_hash, TEST_PASSWORD)


def test_change_password_wrong_current(db_session, make_employee):
    """Un mauvais mot de passe actuel est refusé."""
    employee = make_employee("support", "S001")
    original_hash = employee.password_hash

    with pytest.raises(ValidationError, match="actuel incorrect"):
        change_password(
            db_session, employee, "MauvaisMotDePasse!", NEW_PASSWORD
        )

    assert employee.password_hash == original_hash


def test_change_password_weak_password(db_session, make_employee):
    """Un nouveau mot de passe trop faible est refusé."""
    employee = make_employee("support", "S001")
    original_hash = employee.password_hash

    with pytest.raises(ValidationError):
        change_password(
            db_session, employee, TEST_PASSWORD, "123"
        )

    assert employee.password_hash == original_hash


def test_change_password_must_be_different(db_session, make_employee):
    """Le nouveau mot de passe doit être différent de l'ancien."""
    employee = make_employee("support", "S001")
    original_hash = employee.password_hash

    with pytest.raises(ValidationError, match="différent"):
        change_password(
            db_session, employee, TEST_PASSWORD, TEST_PASSWORD
        )

    assert employee.password_hash == original_hash
