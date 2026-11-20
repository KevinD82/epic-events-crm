"""Contrôles des options de filtrage et des permissions de l'interface."""
from contextlib import nullcontext
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

import epicevents
from rich.console import Console


def _employee(role, employee_id=1):
    return SimpleNamespace(id=employee_id, department=SimpleNamespace(name=role))


def _event(event_id, support_id=None):
    support = (SimpleNamespace(id=support_id, full_name="Support test")
               if support_id is not None else None)
    return SimpleNamespace(
        id=event_id, name=f"Événement {event_id}",
        client=SimpleNamespace(full_name="Client test"),
        start_date=datetime(2027, 1, 1, tzinfo=timezone.utc),
        end_date=datetime(2027, 1, 2, tzinfo=timezone.utc),
        location="Lille", attendees=10, support_contact=support,
    )


@pytest.mark.parametrize("option,expected", [
    (None, "Événement 1"),
    ("--unassigned", "Événement 1"),
    ("--mine", "Événement 2"),
])
def test_event_filters(monkeypatch, capsys, option, expected):
    role = "support" if option == "--mine" else "gestion"
    monkeypatch.setattr(epicevents, "console", Console(width=200, force_terminal=False))
    monkeypatch.setattr(epicevents, "SessionLocal", lambda: nullcontext())
    monkeypatch.setattr(epicevents, "require_authentication", lambda _session: _employee(role))
    monkeypatch.setattr(epicevents.services, "list_events", lambda _session, _employee: [_event(1), _event(2, 1), _event(3, 5)])
    args = ["epicevents.py", "events"] + ([option] if option else [])
    assert epicevents.main(args) == 0
    output = capsys.readouterr().out
    assert expected in output
    if option == "--unassigned":
        assert "Événement 2" not in output
    if option == "--mine":
        assert "Événement 1" not in output
        assert "Événement 3" not in output


@pytest.mark.parametrize("role,option", [
    ("support", "--unassigned"),
    ("commercial", "--unassigned"),
    ("gestion", "--mine"),
    ("commercial", "--mine"),
])
def test_event_filter_denied_for_other_roles(monkeypatch, capsys, role, option):
    monkeypatch.setattr(epicevents, "console", Console(width=200, force_terminal=False))
    monkeypatch.setattr(epicevents, "SessionLocal", lambda: nullcontext())
    monkeypatch.setattr(epicevents, "require_authentication", lambda _session: _employee(role))
    monkeypatch.setattr(epicevents.services, "list_events", lambda _session, _employee: [_event(1)])
    assert epicevents.main(["epicevents.py", "events", option]) == 1
    assert "non autorisée" in capsys.readouterr().out


@pytest.mark.parametrize("command,option", [
    ("events", "--bad"), ("contracts", "--bad"),
    ("events", "--mine --unassigned"),
])
def test_unknown_options_rejected(command, option, capsys):
    args = ["epicevents.py", command] + option.split()
    assert epicevents.main(args) == 2
    assert "Commandes disponibles" in capsys.readouterr().out


def test_contracts_filter_dispatch(monkeypatch):
    calls = []
    monkeypatch.setitem(epicevents.COMMANDS, "contracts", (lambda **kwargs: calls.append(kwargs), ()))
    for option, expected in [("--unsigned", {"unsigned": True}), ("--unpaid", {"unpaid": True})]:
        assert epicevents.main(["epicevents.py", "contracts", option]) == 0
        assert calls.pop() == expected
