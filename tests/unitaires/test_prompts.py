"""Tests unitaires des saisies au clavier (crm/prompts.py)."""

from crm import prompts
from crm.validators import validate_email


def _answers(*values):
    """Fausse fonction de saisie qui renvoie les réponses données, dans l'ordre."""
    iterator = iter(values)
    return lambda _prompt="", **kwargs: next(iterator)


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


def test_prompt_optional_field_returns_none_when_empty(monkeypatch):
    monkeypatch.setattr("builtins.input", _answers("   "))
    assert prompts.prompt_optional_field("Email", "a@b.fr", validate_email) is None


def test_prompt_optional_field_validates_new_value(monkeypatch, capsys):
    monkeypatch.setattr("builtins.input", _answers("faux", "Nouveau@EpicEvents.fr"))
    result = prompts.prompt_optional_field("Email", "a@b.fr", validate_email)
    assert result == "nouveau@epicevents.fr"
    assert "Erreur : Adresse email invalide." in capsys.readouterr().out