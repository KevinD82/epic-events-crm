"""Accès aux données : requêtes de lecture et d'écriture (couche Repository)."""

from typing import Optional

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from crm.database import Base
from crm.models import Client, Contract, Department, Employee, Event


def get_all_clients(session: Session) -> list[Client]:
    """Retourne tous les clients, triés par nom, avec leur commercial."""
    query = (
        select(Client)
        .options(selectinload(Client.sales_contact))
        .order_by(Client.full_name, Client.id)
    )
    return list(session.scalars(query))


def get_all_contracts(session: Session) -> list[Contract]:
    """Retourne tous les contrats, du plus ancien au plus récent, avec leur client."""
    query = (
        select(Contract)
        .options(selectinload(Contract.client).selectinload(Client.sales_contact))
        .order_by(Contract.id)
    )
    return list(session.scalars(query))


def get_all_events(session: Session) -> list[Event]:
    """Retourne tous les événements, par date de début, avec contrat et support."""
    query = (
        select(Event)
        .options(
            selectinload(Event.contract).selectinload(Contract.client),
            selectinload(Event.support_contact),
        )
        .order_by(Event.start_date, Event.id)
    )
    return list(session.scalars(query))


def get_department_by_name(session: Session, name: str) -> Optional[Department]:
    """Retourne le département portant ce nom, ou None s'il n'existe pas."""
    return session.scalar(select(Department).where(Department.name == name))


def find_employee_by_email_or_number(
    session: Session, email: str, employee_number: str
) -> Optional[Employee]:
    """Retourne un employé ayant cet email ou ce numéro, ou None s'il n'y en a pas."""
    query = select(Employee).where(
        or_(Employee.email == email, Employee.employee_number == employee_number)
    )
    return session.scalar(query)


def add(session: Session, instance: Base) -> None:
    """Ajoute un objet à la session et l'envoie en base pour obtenir son identifiant."""
    session.add(instance)
    session.flush()