"""Tests unitaires du hachage des mots de passe (crm/security.py)."""

import pytest

from crm.security import hash_password, verify_password

PASSWORD = "EpicEvents2026!"


@pytest.fixture
def stored_hash():
    """Hash d'un mot de passe connu, comme s'il était stocké en base."""
    return hash_password(PASSWORD)


def test_hash_is_argon2id_and_never_the_password(stored_hash):
    assert stored_hash.startswith("$argon2id$")
    assert PASSWORD not in stored_hash


def test_same_password_gives_different_hashes():
    assert hash_password(PASSWORD) != hash_password(PASSWORD)


def test_verify_accepts_correct_password(stored_hash):
    assert verify_password(stored_hash, PASSWORD) is True


def test_verify_rejects_wrong_password(stored_hash):
    assert verify_password(stored_hash, "MauvaisMotDePasse1!") is False


def test_verify_rejects_invalid_hash():
    assert verify_password("pas-un-hash-argon2", PASSWORD) is False