"""Logique métier : vérifie les droits avant d'accéder aux données (couche Service)."""

from typing import Optional

from sqlalchemy.orm import Session

from crm import repositories
from crm.models import Client, Contract, Employee, Event
from crm.permissions import ALL_DEPARTMENTS, require_permission
from crm.security import hash_password
from crm.validators import (
    ValidationError,
    validate_choice,
    validate_email,
    validate_employee_number,
    validate_full_name,
    validate_password,
)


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


def check_employee_number_available(
    session: Session, value: str, exclude_id: Optional[int] = None
) -> str:
    """Valide un numéro d'employé et vérifie qu'aucun autre collaborateur ne l'utilise."""
    employee_number = validate_employee_number(value)
    existing = repositories.get_employee_by_number(session, employee_number)
    if existing is not None and existing.id != exclude_id:
        raise ValidationError("Ce numéro d'employé est déjà utilisé.")
    return employee_number


def check_employee_email_available(
    session: Session, value: str, exclude_id: Optional[int] = None
) -> str:
    """Valide un email et vérifie qu'aucun autre collaborateur ne l'utilise."""
    email = validate_email(value)
    existing = repositories.get_employee_by_email(session, email)
    if existing is not None and existing.id != exclude_id:
        raise ValidationError("Cet email est déjà utilisé par un autre collaborateur.")
    return email


def create_employee(
    session: Session,
    current_employee: Employee,
    *,
    employee_number: str,
    full_name: str,
    email: str,
    department_name: str,
    password: str,
) -> Employee:
    """Crée un collaborateur, si l'employé connecté appartient à la gestion.

    Lève PermissionDeniedError si l'action est interdite,
    et ValidationError si une donnée est invalide ou déjà utilisée.
    """
    require_permission(current_employee, "create_employee")

    employee_number = check_employee_number_available(session, employee_number)
    full_name = validate_full_name(full_name)
    email = check_employee_email_available(session, email)
    department_name = validate_choice(department_name, "département", ALL_DEPARTMENTS)
    validate_password(password)

    department = repositories.get_department_by_name(session, department_name)
    if department is None:
        raise ValidationError(f"Département « {department_name} » introuvable.")

    employee = Employee(
        employee_number=employee_number,
        full_name=full_name,
        email=email,
        password_hash=hash_password(password),
        department=department,
    )
    repositories.add(session, employee)
    session.commit()
    return employee