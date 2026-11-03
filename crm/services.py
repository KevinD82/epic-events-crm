"""Logique métier : vérifie les droits avant d'accéder aux données (couche Service)."""

from sqlalchemy.orm import Session

from crm import repositories
from crm.models import Client, Contract, Employee, Event
from crm.permissions import require_permission


def list_clients(session: Session, employee: Employee) -> list[Client]:
    """Retourne tous les clients, si l'employé a le droit de les consulter."""
    require_permission(employee, "read_clients")
    return repositories.get_all_clients(session)


def list_contracts(session: Session, employee: Employee) -> list[Contract]:
    """Retourne tous les contrats, si l'employé a le droit de les consulter."""
    require_permission(employee, "read_contracts")
    return repositories.get_all_contracts(session)


def list_events(session: Session, employee: Employee) -> list[Event]:
    """Retourne tous les événements, si l'employé a le droit de les consulter."""
    require_permission(employee, "read_events")
    return repositories.get_all_events(session)