"""Tests unitaires des jetons JWT et du fichier de jeton (crm/auth.py)."""

from datetime import datetime, timedelta, timezone

import jwt
import pytest

from crm import auth
from crm.auth import (
    AuthenticationError,
    create_access_token,
    decode_access_token,
    delete_token,
    load_token,
    save_token,
)

TEST_SECRET = "cle-de-test-uniquement-" + "x" * 64


@pytest.fixture(autouse=True)
def jwt_settings(monkeypatch):
    """Utilise une clé et une durée de test, indépendantes du fichier .env."""
    monkeypatch.setenv("JWT_SECRET_KEY", TEST_SECRET)
    monkeypatch.setenv("JWT_EXPIRATION_MINUTES", "5")


@pytest.fixture
def token_file(tmp_path, monkeypatch):
    """Redirige le fichier de jeton vers un dossier temporaire."""
    path = tmp_path / ".epicevents" / "token"
    monkeypatch.setattr(auth, "TOKEN_FILE", path)
    return path


def _in_five_minutes():
    """Date d'expiration future, pour fabriquer de faux jetons."""
    return datetime.now(timezone.utc) + timedelta(minutes=5)


# --- Création et vérification des jetons ---


def test_valid_token_returns_employee_id():
    assert decode_access_token(create_access_token(42)) == 42


def test_token_expires_after_configured_minutes():
    token = create_access_token(42)
    payload = jwt.decode(token, TEST_SECRET, algorithms=["HS256"])
    assert payload["exp"] - payload["iat"] == 5 * 60


def test_payload_contains_no_sensitive_data():
    token = create_access_token(42)
    payload = jwt.decode(token, TEST_SECRET, algorithms=["HS256"])
    assert set(payload) == {"sub", "iat", "exp"}


def test_expired_token_is_rejected(monkeypatch):
    monkeypatch.setenv("JWT_EXPIRATION_MINUTES", "-1")
    token = create_access_token(42)
    with pytest.raises(AuthenticationError, match="expirée"):
        decode_access_token(token)


def test_token_signed_with_another_key_is_rejected():
    payload = {"sub": "1", "exp": _in_five_minutes()}
    forged = jwt.encode(payload, "autre-cle-" + "x" * 64, algorithm="HS256")
    with pytest.raises(AuthenticationError, match="invalide"):
        decode_access_token(forged)


def test_unsigned_token_alg_none_is_rejected():
    payload = {"sub": "1", "exp": _in_five_minutes()}
    forged = jwt.encode(payload, "", algorithm="none")
    with pytest.raises(AuthenticationError, match="invalide"):
        decode_access_token(forged)


def test_token_without_expiration_is_rejected():
    token = jwt.encode({"sub": "42"}, TEST_SECRET, algorithm="HS256")
    with pytest.raises(AuthenticationError, match="invalide"):
        decode_access_token(token)


def test_malformed_token_is_rejected():
    with pytest.raises(AuthenticationError, match="invalide"):
        decode_access_token("ceci-n-est-pas-un-jeton")


def test_missing_secret_key_stops_the_application(monkeypatch):
    monkeypatch.delenv("JWT_SECRET_KEY")
    with pytest.raises(RuntimeError, match="JWT_SECRET_KEY"):
        create_access_token(42)


# --- Fichier de jeton ---


def test_saved_token_can_be_loaded(token_file):
    save_token("jeton-de-test")
    assert token_file.exists()
    assert load_token() == "jeton-de-test"


def test_load_without_token_means_not_logged_in(token_file):
    with pytest.raises(AuthenticationError, match="pas connecté"):
        load_token()


def test_delete_token_logs_out(token_file):
    save_token("jeton-de-test")
    delete_token()
    assert not token_file.exists()
    delete_token()  # une seconde déconnexion ne provoque pas d'erreur