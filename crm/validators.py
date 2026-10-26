"""Fonctions de validation des données saisies par les utilisateurs."""

import re

EMAIL_MAX_LENGTH = 255
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

PASSWORD_MIN_LENGTH = 12
PASSWORD_MAX_LENGTH = 128


def validate_email(email: str) -> str:
    """Nettoie et vérifie une adresse email.

    Retourne l'email nettoyé (sans espaces, en minuscules).
    Lève ValueError si l'email est invalide.
    """
    email = email.strip().lower()
    if len(email) > EMAIL_MAX_LENGTH:
        raise ValueError(f"L'email ne doit pas dépasser {EMAIL_MAX_LENGTH} caractères.")
    if not EMAIL_PATTERN.match(email):
        raise ValueError("Adresse email invalide.")
    return email


def validate_password(password: str) -> str:
    """Vérifie qu'un mot de passe respecte la politique de sécurité.

    Règles : 12 à 128 caractères, pas d'espace au début ou à la fin,
    au moins une minuscule, une majuscule, un chiffre et un caractère spécial.
    Retourne le mot de passe inchangé. Lève ValueError s'il est refusé.
    """
    if len(password) < PASSWORD_MIN_LENGTH:
        raise ValueError(
            f"Le mot de passe doit contenir au moins {PASSWORD_MIN_LENGTH} caractères."
        )
    if len(password) > PASSWORD_MAX_LENGTH:
        raise ValueError(
            f"Le mot de passe ne doit pas dépasser {PASSWORD_MAX_LENGTH} caractères."
        )
    if password != password.strip():
        raise ValueError("Le mot de passe ne doit pas commencer ni finir par un espace.")
    if not any(char.islower() for char in password):
        raise ValueError("Le mot de passe doit contenir au moins une minuscule.")
    if not any(char.isupper() for char in password):
        raise ValueError("Le mot de passe doit contenir au moins une majuscule.")
    if not any(char.isdigit() for char in password):
        raise ValueError("Le mot de passe doit contenir au moins un chiffre.")
    if not any(not char.isalnum() for char in password):
        raise ValueError("Le mot de passe doit contenir au moins un caractère spécial.")
    return password


def validate_required_text(value: str, field_name: str, max_length: int) -> str:
    """Nettoie un texte obligatoire et vérifie sa longueur.

    Retourne le texte sans espaces au début ni à la fin.
    Lève ValueError si le texte est vide ou trop long.
    """
    value = value.strip()
    if not value:
        raise ValueError(f"Le champ « {field_name} » est obligatoire.")
    if len(value) > max_length:
        raise ValueError(
            f"Le champ « {field_name} » ne doit pas dépasser {max_length} caractères."
        )
    return value