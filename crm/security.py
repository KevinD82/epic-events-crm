"""Hachage et vérification des mots de passe avec Argon2."""

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    """Retourne le hash Argon2 (salé automatiquement) d'un mot de passe en clair."""
    return _hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    """Vérifie qu'un mot de passe en clair correspond au hash stocké en base."""
    try:
        return _hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False