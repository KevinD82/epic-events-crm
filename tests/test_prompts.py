"""Tests unitaires des saisies au clavier (crm/prompts.py)."""

from crm import prompts
from crm.validators import validate_email


def _answers(*values):
    """Fausse fonction de saisie qui renvoie les réponses données, dans l'ordre."""
    iterator = iter(values)
    return lambda _prompt="": next(iterator)


def test_prompt_field_asks_again_until_valid(monkeypatch, capsys):
    monkeypatch.setattr("builtins.input", _answers("kevin", " Kevin@EpicEvents.fr "))
    assert prompts.prompt_field("Email", validate_email) == "kevin@epicevents.fr"
    assert "Erreur : Adresse email invalide." in capsys.readouterr().out


def test_prompt_password_rejects_weak_and_mismatched_passwords(monkeypatch, capsys):
    monkeypatch.setattr(
        prompts,
        "getpass",
        _answers(
            "court",
            "EpicEvents2026!",
            "AutreMotDePasse1!",
            "EpicEvents2026!",
            "EpicEvents2026!",
        ),
    )
    assert prompts.prompt_password() == "EpicEvents2026!"
    output = capsys.readouterr().out
    assert "au moins 12 caractères" in output
    assert "ne correspondent pas" in output