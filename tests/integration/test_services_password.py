
"""Tests d'intégration du changement de mot de passe."""

import pytest

from crm.permissions import PermissionDeniedError
from crm.security import verify_password
from crm.services import NotFoundError, change_password, reset_password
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


def test_reset_password_requires_a_manager(db_session, make_employee):
    """Un collaborateur du support ne peut pas réinitialiser un autre compte."""
    support = make_employee("support", "S001")
    colleague = make_employee("commercial", "C001")
    original_hash = colleague.password_hash
    with pytest.raises(PermissionDeniedError):
        reset_password(db_session, support, colleague.id)
    assert colleague.password_hash == original_hash


def test_reset_password_then_change(db_session, make_employee):
    """Un mot de passe provisoire est utilisable, puis remplacé par le salarié."""
    manager = make_employee("gestion", "G001")
    support = make_employee("support", "S001")
    temporary = reset_password(db_session, manager, support.id)

    db_session.refresh(support)
    assert support.must_change_password is True
    assert verify_password(support.password_hash, temporary)
    assert not verify_password(support.password_hash, TEST_PASSWORD)

    change_password(db_session, support, temporary, NEW_PASSWORD)
    db_session.refresh(support)
    assert support.must_change_password is False
    assert verify_password(support.password_hash, NEW_PASSWORD)
    assert not verify_password(support.password_hash, temporary)


def test_manager_cannot_reset_self(db_session, make_employee):
    manager = make_employee("gestion", "G001")
    with pytest.raises(PermissionDeniedError):
        reset_password(db_session, manager, manager.id)


def test_cannot_reset_temporary_employee(db_session, make_employee, departments):
    from crm.services import ensure_placeholder_employee

    manager = make_employee("gestion", "G001")
    temporary_employee = ensure_placeholder_employee(db_session)
    with pytest.raises(PermissionDeniedError):
        reset_password(db_session, manager, temporary_employee.id)


def test_reset_unknown_employee(db_session, make_employee):
    manager = make_employee("gestion", "G001")
    with pytest.raises(NotFoundError):
        reset_password(db_session, manager, 999999)
