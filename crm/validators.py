"""Fonctions de validation des données saisies par les utilisateurs."""

import re
from collections.abc import Collection
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Optional
from zoneinfo import ZoneInfo

EMAIL_MAX_LENGTH = 255
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

PASSWORD_MIN_LENGTH = 12
PASSWORD_MAX_LENGTH = 128

PHONE_MAX_LENGTH = 30
PHONE_PATTERN = re.compile(r"^\(?\+?[0-9 .()\-]+$")
PHONE_MIN_DIGITS = 6
PHONE_MAX_DIGITS = 15

AMOUNT_MAX = Decimal("99999999.99")

PARIS = ZoneInfo("Europe/Paris")
DATETIME_FORMAT = "%d/%m/%Y %H:%M"
ATTENDEES_MIN = 1
ATTENDEES_MAX = 100_000
NOTES_MAX_LENGTH = 2000


class ValidationError(ValueError):
    """Levée quand une donnée saisie ne respecte pas les règles de validation."""


def validate_email(email: str) -> str:
    """Nettoie et vérifie une adresse email.

    Retourne l'email nettoyé (sans espaces, en minuscules).
    Lève ValueError si l'email est invalide.
    """
    email = email.strip().lower()
    if len(email) > EMAIL_MAX_LENGTH:
        raise ValidationError(f"L'email ne doit pas dépasser {EMAIL_MAX_LENGTH} caractères.")
    if not EMAIL_PATTERN.match(email):
        raise ValidationError("Adresse email invalide.")
    return email


def validate_password(password: str) -> str:
    """Vérifie qu'un mot de passe respecte la politique de sécurité.

    Règles : 12 à 128 caractères, pas d'espace au début ou à la fin,
    au moins une minuscule, une majuscule, un chiffre et un caractère spécial.
    Retourne le mot de passe inchangé. Lève ValueError s'il est refusé.
    """
    if len(password) < PASSWORD_MIN_LENGTH:
        raise ValidationError(
            f"Le mot de passe doit contenir au moins {PASSWORD_MIN_LENGTH} caractères."
        )
    if len(password) > PASSWORD_MAX_LENGTH:
        raise ValidationError(
            f"Le mot de passe ne doit pas dépasser {PASSWORD_MAX_LENGTH} caractères."
        )
    if password != password.strip():
        raise ValidationError("Le mot de passe ne doit pas commencer ni finir par un espace.")
    if not any(char.islower() for char in password):
        raise ValidationError("Le mot de passe doit contenir au moins une minuscule.")
    if not any(char.isupper() for char in password):
        raise ValidationError("Le mot de passe doit contenir au moins une majuscule.")
    if not any(char.isdigit() for char in password):
        raise ValidationError("Le mot de passe doit contenir au moins un chiffre.")
    if not any(not char.isalnum() for char in password):
        raise ValidationError("Le mot de passe doit contenir au moins un caractère spécial.")
    return password


def validate_required_text(value: str, field_name: str, max_length: int) -> str:
    """Nettoie un texte obligatoire et vérifie sa longueur.

    Retourne le texte sans espaces au début ni à la fin.
    Lève ValueError si le texte est vide ou trop long.
    """
    value = value.strip()
    if not value:
        raise ValidationError(f"Le champ « {field_name} » est obligatoire.")
    if len(value) > max_length:
        raise ValidationError(
            f"Le champ « {field_name} » ne doit pas dépasser {max_length} caractères."
        )
    return value


def validate_id(value: str) -> int:
    """Convertit un identifiant saisi en nombre entier strictement positif.

    Lève ValidationError si la valeur n'est pas un entier supérieur à zéro.
    """
    try:
        identifier = int(value)
    except ValueError:
        identifier = 0
    if identifier <= 0:
        raise ValidationError(f"Identifiant invalide : « {value} ».")
    return identifier


def validate_choice(value: str, field_name: str, choices: Collection[str]) -> str:
    """Vérifie que la valeur fait partie des choix autorisés (sans tenir compte de la casse).

    Retourne la valeur nettoyée. Lève ValidationError si elle n'est pas autorisée.
    """
    value = value.strip().lower()
    if value not in choices:
        options = ", ".join(sorted(choices))
        raise ValidationError(f"Le champ « {field_name} » doit valoir : {options}.")
    return value


def validate_employee_number(value: str) -> str:
    """Vérifie un numéro d'employé (obligatoire, 20 caractères au maximum)."""
    return validate_required_text(value, "numéro d'employé", 20)


def validate_full_name(value: str) -> str:
    """Vérifie un nom complet.

    Obligatoire, 100 caractères au maximum, et au moins une lettre : un nom fait
    uniquement de chiffres ou de symboles est presque toujours une erreur de saisie.
    """
    full_name = validate_required_text(value, "nom complet", 100)
    if not any(char.isalpha() for char in full_name):
        raise ValidationError("Le nom complet doit contenir au moins une lettre.")
    return full_name


def validate_phone(value: str) -> str:
    """Vérifie un numéro de téléphone.

    Caractères acceptés : chiffres, espaces, points, tirets, parenthèses, et un « + »
    au début ou juste après une parenthèse ouvrante. Entre 6 et 15 chiffres.
    """
    phone = value.strip()
    digits = sum(char.isdigit() for char in phone)
    if (
        len(phone) > PHONE_MAX_LENGTH
        or not PHONE_PATTERN.match(phone)
        or not PHONE_MIN_DIGITS <= digits <= PHONE_MAX_DIGITS
    ):
        raise ValidationError("Numéro de téléphone invalide.")
    return phone


def validate_company_name(value: str) -> str:
    """Vérifie un nom d'entreprise (obligatoire, 100 caractères au maximum)."""
    return validate_required_text(value, "entreprise", 100)


def validate_amount(value: str, field_name: str) -> Decimal:
    """Convertit un montant saisi en Decimal à deux décimales.

    Accepte la virgule ou le point, et les espaces entre les milliers.
    Lève ValidationError si le montant est mal écrit, négatif, trop grand
    ou s'il a plus de deux chiffres après la virgule.
    """
    text = value.strip().replace(" ", "").replace(",", ".")
    try:
        amount = Decimal(text)
    except InvalidOperation:
        amount = None
    if amount is None or not amount.is_finite():
        raise ValidationError(
            f"Le champ « {field_name} » doit être un montant (exemple : 1500,50)."
        )
    if amount != amount.quantize(Decimal("0.01")):
        raise ValidationError(
            f"Le champ « {field_name} » doit avoir au plus 2 chiffres après la virgule."
        )
    if amount < 0:
        raise ValidationError(f"Le champ « {field_name} » ne peut pas être négatif.")
    if amount > AMOUNT_MAX:
        raise ValidationError(
            f"Le champ « {field_name} » ne doit pas dépasser 99 999 999,99."
        )
    return amount.quantize(Decimal("0.01"))


def validate_datetime(value: str, field_name: str) -> datetime:
    """Convertit une date saisie au format JJ/MM/AAAA HH:MM, à l'heure de Paris.

    Lève ValidationError si la date est mal écrite ou n'existe pas.
    """
    try:
        naive = datetime.strptime(value.strip(), DATETIME_FORMAT)
    except ValueError:
        raise ValidationError(
            f"Le champ « {field_name} » doit être au format JJ/MM/AAAA HH:MM."
        ) from None
    return naive.replace(tzinfo=PARIS)


def validate_attendees(value: str) -> int:
    """Vérifie un nombre de participants : un entier entre 1 et 100 000."""
    try:
        attendees = int(value.strip())
    except ValueError:
        attendees = 0
    if not ATTENDEES_MIN <= attendees <= ATTENDEES_MAX:
        raise ValidationError(
            "Le nombre de participants doit être un entier entre 1 et 100 000."
        )
    return attendees


def validate_location(value: str) -> str:
    """Vérifie un lieu (obligatoire, 255 caractères au maximum)."""
    return validate_required_text(value, "lieu", 255)


def validate_notes(value: str) -> Optional[str]:
    """Nettoie des notes facultatives ; une saisie vide donne None.

    Lève ValidationError si les notes dépassent 2 000 caractères.
    """
    notes = value.strip()
    if not notes:
        return None
    if len(notes) > NOTES_MAX_LENGTH:
        raise ValidationError(
            f"Les notes ne doivent pas dépasser {NOTES_MAX_LENGTH} caractères."
        )
    return notes


def validate_event_name(value: str) -> str:
    """Vérifie un nom d'événement (obligatoire, 150 caractères au maximum)."""
    return validate_required_text(value, "nom de l'événement", 150)