"""Tests unitaires de la configuration de la connexion (crm/database.py)."""

import pytest

from crm.database import get_database_url


def test_database_url_never_shows_password(monkeypatch):
    monkeypatch.setenv("DB_PASSWORD", "MotDePasseDeTest")
    url = get_database_url()
    assert url.password == "MotDePasseDeTest"
    assert "MotDePasseDeTest" not in str(url)


def test_missing_database_variable_stops_the_application(monkeypatch):
    monkeypatch.delenv("DB_PASSWORD")
    with pytest.raises(RuntimeError, match="DB_PASSWORD"):
        get_database_url()