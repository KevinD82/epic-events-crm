"""Tests unitaires des validateurs de saisie (crm/validators.py)."""

from datetime import datetime, timedelta
from decimal import Decimal

import pytest

from crm.validators import (
    PARIS,
    ValidationError,
    validate_amount,
    validate_attendees,
    validate_choice,
    validate_company_name,
    validate_datetime,
    validate_email,
    validate_event_name,
    validate_full_name,
    validate_id,
    validate_location,
    validate_notes,
    validate_password,
    validate_phone,
    validate_required_text,
)


def test_validate_email_cleans_spaces_and_case():
    assert validate_email("  Kevin@EpicEvents.FR ") == "kevin@epicevents.fr"


@pytest.mark.parametrize(
    "email",
    ["kevin", "kevin@epicevents", "kevin @epicevents.fr", "kevin@@epicevents.fr", ""],
)
def test_validate_email_rejects_invalid_format(email):
    with pytest.raises(ValueError, match="invalide"):
        validate_email(email)


def test_validate_email_rejects_too_long():
    email = "a" * 250 + "@epicevents.fr"
    with pytest.raises(ValueError, match="255"):
        validate_email(email)


def test_validate_password_accepts_valid_password():
    assert validate_password("EpicEvents2026!") == "EpicEvents2026!"


@pytest.mark.parametrize(
    "password, message",
    [
        ("Court1!", "au moins 12"),
        ("A1!" + "a" * 126, "dépasser 128"),
        (" EpicEvents2026!", "espace"),
        ("EPICEVENTS2026!", "minuscule"),
        ("epicevents2026!", "majuscule"),
        ("EpicEventsCrm!", "chiffre"),
        ("EpicEvents2026", "caractère spécial"),
    ],
)
def test_validate_password_rejects_weak_password(password, message):
    with pytest.raises(ValueError, match=message):
        validate_password(password)


def test_validate_required_text_strips_spaces():
    result = validate_required_text("  Kevin Casey ", "nom complet", 100)
    assert result == "Kevin Casey"


def test_validate_required_text_rejects_empty():
    with pytest.raises(ValueError, match="obligatoire"):
        validate_required_text("   ", "nom complet", 100)


def test_validate_required_text_rejects_too_long():
    with pytest.raises(ValueError, match="100"):
        validate_required_text("a" * 101, "nom complet", 100)


def test_validate_id_accepts_positive_integer():
    assert validate_id(" 3 ") == 3


@pytest.mark.parametrize("value", ["abc", "0", "-2", "", "3.5"])
def test_validate_id_rejects_invalid_values(value):
    with pytest.raises(ValidationError, match="Identifiant invalide"):
        validate_id(value)


def test_validate_choice_accepts_allowed_value():
    assert validate_choice(" Support ", "département", {"gestion", "support"}) == "support"


def test_validate_choice_lists_allowed_values():
    with pytest.raises(ValidationError, match="gestion, support"):
        validate_choice("stagiaire", "département", {"support", "gestion"})


@pytest.mark.parametrize(
    "value, expected",
    [
        (" +678 123 456 78 ", "+678 123 456 78"),
        ("03.20.12.34.56", "03.20.12.34.56"),
        ("(+33) 6-12-34-56-78", "(+33) 6-12-34-56-78"),
    ],
)
def test_validate_phone_accepts_common_formats(value, expected):
    assert validate_phone(value) == expected


@pytest.mark.parametrize(
    "value",
    ["", "abc", "12345", "06 12 34 56 78 x", "06+12345678", "1234567890123456", "- - -"],
)
def test_validate_phone_rejects_invalid_values(value):
    with pytest.raises(ValidationError, match="téléphone invalide"):
        validate_phone(value)


def test_validate_company_name_is_required():
    with pytest.raises(ValidationError, match="entreprise"):
        validate_company_name("   ")


@pytest.mark.parametrize("value", ["Aliénor Vichum", "Jean-Pierre O'Connor", "Louis XIV"])
def test_validate_full_name_accepts_real_names(value):
    assert validate_full_name(value) == value


@pytest.mark.parametrize("value", ["06 99 88 77 66", "1234", "-- !!"])
def test_validate_full_name_requires_a_letter(value):
    with pytest.raises(ValidationError, match="au moins une lettre"):
        validate_full_name(value)


@pytest.mark.parametrize(
    "value, expected",
    [
        ("1500", "1500.00"),
        (" 1 500,5 ", "1500.50"),
        ("0", "0.00"),
        ("99999999.99", "99999999.99"),
    ],
)
def test_validate_amount_accepts_valid_amounts(value, expected):
    result = validate_amount(value, "montant total")
    assert isinstance(result, Decimal)
    assert str(result) == expected


@pytest.mark.parametrize(
    "value, message",
    [
        ("abc", "doit être un montant"),
        ("", "doit être un montant"),
        ("NaN", "doit être un montant"),
        ("Infinity", "doit être un montant"),
        ("12.345", "2 chiffres"),
        ("-5", "négatif"),
        ("100000000", "dépasser"),
    ],
)
def test_validate_amount_rejects_invalid_amounts(value, message):
    with pytest.raises(ValidationError, match=message):
        validate_amount(value, "montant total")


def test_validate_datetime_attaches_paris_time_zone():
    result = validate_datetime(" 04/06/2027 13:00 ", "date de début")
    assert result == datetime(2027, 6, 4, 13, 0, tzinfo=PARIS)
    assert result.utcoffset() == timedelta(hours=2)


@pytest.mark.parametrize(
    "value", ["2027-06-04 13:00", "31/02/2027 10:00", "04/06/2027", "abc", ""]
)
def test_validate_datetime_rejects_invalid_dates(value):
    with pytest.raises(ValidationError, match="JJ/MM/AAAA HH:MM"):
        validate_datetime(value, "date de début")


@pytest.mark.parametrize("value, expected", [("75", 75), (" 1 ", 1)])
def test_validate_attendees_accepts_valid_numbers(value, expected):
    assert validate_attendees(value) == expected


@pytest.mark.parametrize("value", ["0", "-3", "abc", "100001", "7.5"])
def test_validate_attendees_rejects_invalid_numbers(value):
    with pytest.raises(ValidationError, match="entre 1 et 100 000"):
        validate_attendees(value)


def test_validate_location_is_required():
    with pytest.raises(ValidationError, match="lieu"):
        validate_location("   ")


@pytest.mark.parametrize("value, expected", [("   ", None), ("  Le DJ  ", "Le DJ")])
def test_validate_notes_are_optional_and_cleaned(value, expected):
    assert validate_notes(value) == expected


def test_validate_notes_rejects_too_long_text():
    with pytest.raises(ValidationError, match="2000"):
        validate_notes("a" * 2001)


@pytest.mark.parametrize("value", ["   ", "a" * 151])
def test_validate_event_name_refuses_empty_or_too_long_names(value):
    with pytest.raises(ValidationError, match="nom de l'événement"):
        validate_event_name(value)