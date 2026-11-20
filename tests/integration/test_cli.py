"""Tests d'intégration des commandes du CRM (epicevents.py)."""

import pytest

from epicevents import main


@pytest.mark.parametrize(
    "argv",
    [
        ["epicevents.py"],
        ["epicevents.py", "commande-inconnue"],
        ["epicevents.py", "whoami", "argument-en-trop"],
        ["epicevents.py", "reset-password"],
    ],
)
def test_wrong_usage_shows_help(argv, capsys):
    assert main(argv) == 2
    assert "Commandes disponibles" in capsys.readouterr().out


def test_protected_command_requires_login(token_file, capsys):
    assert main(["epicevents.py", "whoami"]) == 1
    assert "pas connecté" in capsys.readouterr().out


def test_logout_always_succeeds(token_file, capsys):
    assert main(["epicevents.py", "logout"]) == 0
    assert "déconnecté" in capsys.readouterr().out