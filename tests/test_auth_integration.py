"""Tests d'intégration de l'authentification (crm/auth.py + base de test)."""

import jwt
import pytest

from crm.auth import (
    INVALID_CREDENTIALS,
    AuthenticationError,
    authenticate,
    create_access_token,
    get_current_employee,
    require_authentication,
    save_token,
)
from tests.conftest import TEST_PASSWORD


def _token_lifetime(token_file):
    """Durée de vie, en secondes, du jeton enregistré."""
    token = token_file.read_text(encoding="utf-8")
    payload = jwt.decode(token, options={"verify_signature": False})
    return payload["exp"] - payload["iat"]


# --- authenticate ---


def test_authenticate_with_valid_credentials(db_session, make_employee):
    employee = make_employee("commercial", "C001")
    assert authenticate(db_session, " C001@EpicEvents.fr ", TEST_PASSWORD) is employee


def test_authenticate_rejects_wrong_password(db_session, make_employee):
    make_employee("commercial", "C001")
    with pytest.raises(AuthenticationError) as error:
        authenticate(db_session, "c001@epicevents.fr", "MauvaisMotDePasse1!")
    assert str(error.value) == INVALID_CREDENTIALS


def test_authenticate_rejects_unknown_email_with_same_message(db_session):
    with pytest.raises(AuthenticationError) as error:
        authenticate(db_session, "inconnu@epicevents.fr", TEST_PASSWORD)
    assert str(error.value) == INVALID_CREDENTIALS


# --- get_current_employee et require_authentication ---


def test_get_current_employee_returns_logged_in_employee(
    db_session, make_employee, token_file
):
    employee = make_employee("support", "S001")
    save_token(create_access_token(employee.id))
    assert get_current_employee(db_session) is employee


def test_deleted_account_cannot_use_its_token(db_session, token_file):
    save_token(create_access_token(999999))
    with pytest.raises(AuthenticationError, match="pas connecté"):
        get_current_employee(db_session)
    assert not token_file.exists()


def test_require_authentication_renews_the_token(
    db_session, make_employee, token_file, monkeypatch
):
    employee = make_employee("gestion", "G001")
    monkeypatch.setenv("JWT_EXPIRATION_MINUTES", "1")
    save_token(create_access_token(employee.id))
    assert _token_lifetime(token_file) == 60

    monkeypatch.setenv("JWT_EXPIRATION_MINUTES", "5")
    assert require_authentication(db_session) is employee
    assert _token_lifetime(token_file) == 300