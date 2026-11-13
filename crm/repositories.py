"""Accès aux données : requêtes de lecture et d'écriture (couche Repository)."""

from typing import Optional

from sqlalchemy import select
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


def get_employee_by_email(session: Session, email: str) -> Optional[Employee]:
    """Retourne l'employé ayant cet email, ou None s'il n'y en a pas."""
    return session.scalar(select(Employee).where(Employee.email == email))


def get_employee_by_number(session: Session, employee_number: str) -> Optional[Employee]:
    """Retourne l'employé ayant ce numéro, ou None s'il n'y en a pas."""
    query = select(Employee).where(Employee.employee_number == employee_number)
    return session.scalar(query)


def add(session: Session, instance: Base) -> None:
    """Ajoute un objet à la session et l'envoie en base pour obtenir son identifiant."""
    session.add(instance)
    session.flush()


def get_employee_by_id(session: Session, employee_id: int) -> Optional[Employee]:
    """Retourne l'employé ayant cet identifiant, ou None s'il n'existe pas."""
    return session.get(Employee, employee_id)


def delete(session: Session, instance: Base) -> None:
    """Supprime un objet de la base (la suppression est validée par le service)."""
    session.delete(instance)
    session.flush()


def get_client_by_id(session: Session, client_id: int) -> Optional[Client]:
    """Retourne le client ayant cet identifiant, ou None s'il n'existe pas."""
    return session.get(Client, client_id)


def get_client_by_email(session: Session, email: str) -> Optional[Client]:
    """Retourne le client ayant cet email, ou None s'il n'y en a pas."""
    return session.scalar(select(Client).where(Client.email == email))


def get_all_employees(session: Session) -> list[Employee]:
    """Retourne tous les collaborateurs, triés par nom, avec leur département."""
    query = (
        select(Employee)
        .options(selectinload(Employee.department))
        .order_by(Employee.full_name, Employee.id)
    )
    return list(session.scalars(query))


def get_employees_by_department(session: Session, department_name: str) -> list[Employee]:
    """Retourne les collaborateurs d'un département, triés par nom."""
    query = (
        select(Employee)
        .join(Employee.department)
        .where(Department.name == department_name)
        .order_by(Employee.full_name, Employee.id)
    )
    return list(session.scalars(query))


def get_contract_by_id(session: Session, contract_id: int) -> Optional[Contract]:
    """Retourne le contrat ayant cet identifiant, ou None s'il n'existe pas."""
    return session.get(Contract, contract_id)


def get_event_by_id(session: Session, event_id: int) -> Optional[Event]:
    """Retourne l'événement ayant cet identifiant, ou None s'il n'existe pas."""
    return session.get(Event, event_id)