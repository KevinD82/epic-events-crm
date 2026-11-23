"""Logique métier : vérifie les droits avant d'accéder aux données (couche Service)."""

import secrets
from datetime import datetime
from decimal import Decimal
from typing import Optional

from sentry_sdk import logger as sentry_logger
from sqlalchemy.orm import Session

from crm import repositories
from crm.models import Client, Contract, Department, Employee, Event
from crm.permissions import (
    ALL_DEPARTMENTS,
    SALES,
    SUPPORT,
    PermissionDeniedError,
    require_permission,
)
from crm.security import hash_password, verify_password
from crm.validators import (
    PARIS,
    ValidationError,
    validate_amount,
    validate_attendees,
    validate_choice,
    validate_company_name,
    validate_datetime,
    validate_email,
    validate_employee_number,
    validate_event_name,
    validate_full_name,
    validate_id,
    validate_location,
    validate_notes,
    validate_password,
    validate_phone,
)

PLACEHOLDER_NUMBER = "C000"
PLACEHOLDER_EMAIL = "reattribution@epicevents.fr"
PLACEHOLDER_NAME = "Clients à réattribuer"
UNUSABLE_PASSWORD_HASH = "!"


class NotFoundError(Exception):
    """Levée quand l'objet demandé n'existe pas en base."""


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
    if employee_number.upper() == PLACEHOLDER_NUMBER:
        raise ValidationError("Ce numéro d'employé est réservé.")
    existing = repositories.get_employee_by_number(session, employee_number)
    if existing is not None and existing.id != exclude_id:
        raise ValidationError("Ce numéro d'employé est déjà utilisé.")
    return employee_number


def check_employee_email_available(
    session: Session, value: str, exclude_id: Optional[int] = None
) -> str:
    """Valide un email et vérifie qu'aucun autre collaborateur ne l'utilise."""
    email = validate_email(value)
    if email == PLACEHOLDER_EMAIL:
        raise ValidationError("Cet email est réservé.")
    existing = repositories.get_employee_by_email(session, email)
    if existing is not None and existing.id != exclude_id:
        raise ValidationError("Cet email est déjà utilisé par un autre collaborateur.")
    return email


def _get_department(session: Session, value: str) -> Department:
    """Valide un nom de département et retourne le département correspondant en base."""
    department_name = validate_choice(value, "département", ALL_DEPARTMENTS)
    department = repositories.get_department_by_name(session, department_name)
    if department is None:
        raise ValidationError(f"Département « {department_name} » introuvable.")
    return department


def ensure_placeholder_employee(session: Session) -> Employee:
    """Retourne le collaborateur temporaire, en le créant s'il n'existe pas encore.

    Il reçoit les clients d'un commercial supprimé, en attendant leur réattribution.
    Son mot de passe est inutilisable : il ne peut jamais se connecter.
    """
    placeholder = repositories.get_employee_by_number(session, PLACEHOLDER_NUMBER)
    if placeholder is None:
        placeholder = Employee(
            employee_number=PLACEHOLDER_NUMBER,
            full_name=PLACEHOLDER_NAME,
            email=PLACEHOLDER_EMAIL,
            password_hash=UNUSABLE_PASSWORD_HASH,
            department=_get_department(session, SALES),
        )
        repositories.add(session, placeholder)
    return placeholder


def _release_assignments(
    session: Session, employee: Employee, *, clients: bool, events: bool
) -> tuple[int, int]:
    """Libère les clients et/ou les événements d'un collaborateur qui quitte son rôle.

    Les clients sont rattachés au collaborateur temporaire, les événements
    redeviennent non assignés. Retourne le nombre de clients et d'événements libérés.
    """
    released_clients = list(employee.clients) if clients else []
    if released_clients:
        placeholder = ensure_placeholder_employee(session)
        for client in released_clients:
            client.sales_contact = placeholder

    released_events = list(employee.supported_events) if events else []
    for event in released_events:
        event.support_contact = None

    return len(released_clients), len(released_events)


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
    department = _get_department(session, department_name)
    validate_password(password)

    employee = Employee(
        employee_number=employee_number,
        full_name=full_name,
        email=email,
        password_hash=hash_password(password),
        department=department,
    )
    repositories.add(session, employee)
    session.commit()

    sentry_logger.info(
        "Collaborateur créé : id={employee_id}",
        employee_id=employee.id,
    )

    return employee


def get_employee_to_update(
    session: Session, current_employee: Employee, employee_id: int
) -> Employee:
    """Retourne le collaborateur à modifier, si l'employé connecté en a le droit.

    Lève PermissionDeniedError si l'action est interdite,
    et NotFoundError si le collaborateur n'existe pas.
    """
    require_permission(current_employee, "update_employee")
    employee = repositories.get_employee_by_id(session, employee_id)
    if employee is None:
        raise NotFoundError("Collaborateur introuvable.")
    if employee.employee_number == PLACEHOLDER_NUMBER:
        raise PermissionDeniedError("Le collaborateur temporaire ne peut pas être modifié.")
    return employee


def update_employee(
    session: Session,
    current_employee: Employee,
    employee_id: int,
    *,
    employee_number: Optional[str] = None,
    full_name: Optional[str] = None,
    email: Optional[str] = None,
    department_name: Optional[str] = None,
) -> tuple[Employee, int, int]:
    """Modifie les champs fournis d'un collaborateur ; None conserve la valeur actuelle.

    Toutes les valeurs sont validées avant la moindre modification (tout ou rien).
    Un gestionnaire ne peut pas changer son propre département. Un collaborateur
    qui quitte le commercial ou le support libère ses clients ou ses événements.
    Retourne le collaborateur, puis le nombre de clients et d'événements libérés.
    """
    employee = get_employee_to_update(session, current_employee, employee_id)

    # Les champs fournis sont validés avant tout changement en base.
    new_number = employee.employee_number if employee_number is None else (
        check_employee_number_available(session, employee_number, exclude_id=employee.id)
    )
    new_name = employee.full_name if full_name is None else validate_full_name(full_name)
    new_email = employee.email if email is None else (
        check_employee_email_available(session, email, exclude_id=employee.id)
    )
    new_department = employee.department if department_name is None else (
        _get_department(session, department_name)
    )

    if employee.id == current_employee.id and new_department is not employee.department:
        raise PermissionDeniedError("Vous ne pouvez pas modifier votre propre département.")

    old_name = employee.department.name
    moved_clients, freed_events = _release_assignments(
        session,
        employee,
        clients=old_name == SALES and new_department.name != SALES,
        events=old_name == SUPPORT and new_department.name != SUPPORT,
    )

    employee.employee_number = new_number
    employee.full_name = new_name
    employee.email = new_email
    employee.department = new_department
    session.commit()

    sentry_logger.info(
        "Collaborateur modifié : id={employee_id}",
        employee_id=employee.id,
    )

    return employee, moved_clients, freed_events


def get_employee_to_delete(
    session: Session, current_employee: Employee, employee_id: int
) -> Employee:
    """Retourne le collaborateur à supprimer, si l'employé connecté en a le droit.

    Lève PermissionDeniedError si l'action est interdite (y compris se supprimer
    soi-même ou supprimer le collaborateur temporaire), et NotFoundError si le
    collaborateur n'existe pas.
    """
    require_permission(current_employee, "delete_employee")
    employee = repositories.get_employee_by_id(session, employee_id)
    if employee is None:
        raise NotFoundError("Collaborateur introuvable.")
    if employee.id == current_employee.id:
        raise PermissionDeniedError("Vous ne pouvez pas vous supprimer vous-même.")
    if employee.employee_number == PLACEHOLDER_NUMBER:
        raise PermissionDeniedError("Le collaborateur temporaire ne peut pas être supprimé.")
    return employee


def delete_employee(
    session: Session, current_employee: Employee, employee_id: int
) -> tuple[int, int]:
    """Supprime un collaborateur, si l'employé connecté appartient à la gestion.

    Ses clients sont rattachés au collaborateur temporaire, et ses événements
    redeviennent non assignés. Retourne le nombre de clients réattribués et
    le nombre d'événements libérés.
    """
    employee = get_employee_to_delete(session, current_employee, employee_id)
    released = _release_assignments(session, employee, clients=True, events=True)
    repositories.delete(session, employee)
    session.commit()
    return released


def check_client_email_available(
    session: Session, value: str, exclude_id: Optional[int] = None
) -> str:
    """Valide un email de client et vérifie qu'aucun autre client ne l'utilise."""
    email = validate_email(value)
    existing = repositories.get_client_by_email(session, email)
    if existing is not None and existing.id != exclude_id:
        raise ValidationError("Cet email est déjà utilisé par un autre client.")
    return email


def create_client(
    session: Session,
    current_employee: Employee,
    *,
    full_name: str,
    email: str,
    phone: str,
    company_name: str,
) -> Client:
    """Crée un client rattaché au commercial connecté.

    Lève PermissionDeniedError si l'employé connecté n'est pas commercial,
    et ValidationError si une donnée est invalide ou si l'email est déjà utilisé.
    """
    require_permission(current_employee, "create_client")

    client = Client(
        full_name=validate_full_name(full_name),
        email=check_client_email_available(session, email),
        phone=validate_phone(phone),
        company_name=validate_company_name(company_name),
        sales_contact=current_employee,
    )
    repositories.add(session, client)
    session.commit()
    return client


def get_client_to_update(
    session: Session, current_employee: Employee, client_id: int
) -> Client:
    """Retourne le client à modifier, s'il appartient au commercial connecté.

    Lève PermissionDeniedError si l'employé n'est pas commercial ou si le client
    appartient à un autre commercial, et NotFoundError si le client n'existe pas.
    """
    require_permission(current_employee, "update_client")
    client = repositories.get_client_by_id(session, client_id)
    if client is None:
        raise NotFoundError("Client introuvable.")
    if client.sales_contact_id != current_employee.id:
        raise PermissionDeniedError("Vous ne pouvez modifier que vos propres clients.")
    return client


def update_client(
    session: Session,
    current_employee: Employee,
    client_id: int,
    *,
    full_name: Optional[str] = None,
    email: Optional[str] = None,
    phone: Optional[str] = None,
    company_name: Optional[str] = None,
) -> Client:
    """Modifie les champs fournis d'un client du commercial connecté.

    None conserve la valeur actuelle. Toutes les valeurs sont validées avant
    la moindre modification (tout ou rien).
    """
    client = get_client_to_update(session, current_employee, client_id)

    new_name = client.full_name if full_name is None else validate_full_name(full_name)
    new_email = (
        client.email
        if email is None
        else check_client_email_available(session, email, exclude_id=client.id)
    )
    new_phone = client.phone if phone is None else validate_phone(phone)
    new_company = (
        client.company_name
        if company_name is None
        else validate_company_name(company_name)
    )

    client.full_name = new_name
    client.email = new_email
    client.phone = new_phone
    client.company_name = new_company
    session.commit()
    return client


def list_employees(session: Session, employee: Employee) -> list[Employee]:
    """Retourne tous les collaborateurs, si l'employé connecté appartient à la gestion."""
    require_permission(employee, "read_employees")
    return repositories.get_all_employees(session)


def _get_available_sales_contact(session: Session, employee_id: int) -> Employee:
    """Retourne le commercial ayant cet identifiant, s'il peut recevoir des clients.

    Le collaborateur temporaire est exclu : il ne reçoit des clients
    qu'automatiquement, lors d'une suppression ou d'un changement de rôle.
    """
    sales_contact = repositories.get_employee_by_id(session, employee_id)
    if (
        sales_contact is None
        or sales_contact.department.name != SALES
        or sales_contact.employee_number == PLACEHOLDER_NUMBER
    ):
        raise ValidationError("Choisissez l'identifiant d'un commercial de la liste.")
    return sales_contact


def check_sales_contact(session: Session, value: str) -> Employee:
    """Valide un identifiant saisi et retourne le commercial correspondant."""
    return _get_available_sales_contact(session, validate_id(value))


def list_available_sales_contacts(
    session: Session, current_employee: Employee
) -> list[Employee]:
    """Retourne les commerciaux à qui la gestion peut attribuer un client."""
    require_permission(current_employee, "reassign_client")
    sales_contacts = repositories.get_employees_by_department(session, SALES)
    return [
        employee
        for employee in sales_contacts
        if employee.employee_number != PLACEHOLDER_NUMBER
    ]


def get_client_to_reassign(
    session: Session, current_employee: Employee, client_id: int
) -> Client:
    """Retourne le client à réattribuer, si l'employé connecté appartient à la gestion."""
    require_permission(current_employee, "reassign_client")
    client = repositories.get_client_by_id(session, client_id)
    if client is None:
        raise NotFoundError("Client introuvable.")
    return client


def reassign_client(
    session: Session, current_employee: Employee, client_id: int, sales_contact_id: int
) -> Client:
    """Attribue un client à un autre commercial (réservé à la gestion)."""
    client = get_client_to_reassign(session, current_employee, client_id)
    client.sales_contact = _get_available_sales_contact(session, sales_contact_id)
    session.commit()
    return client


def check_client(session: Session, value: str) -> Client:
    """Valide un identifiant de client saisi et retourne le client correspondant."""
    client = repositories.get_client_by_id(session, validate_id(value))
    if client is None:
        raise ValidationError("Client introuvable.")
    return client


def _check_remaining_amount(total_amount: Decimal, remaining_amount: Decimal) -> None:
    """Vérifie que le reste dû ne dépasse pas le montant total."""
    if remaining_amount > total_amount:
        raise ValidationError("Le reste dû ne peut pas dépasser le montant total.")


def create_contract(
    session: Session,
    current_employee: Employee,
    *,
    client_id: int,
    total_amount: str,
    remaining_amount: Optional[str] = None,
) -> Contract:
    """Crée un contrat non signé pour un client (réservé à la gestion).

    Si le reste dû n'est pas fourni, il vaut le montant total.
    Lève PermissionDeniedError, NotFoundError ou ValidationError.
    """
    require_permission(current_employee, "create_contract")
    client = repositories.get_client_by_id(session, client_id)
    if client is None:
        raise NotFoundError("Client introuvable.")

    total = validate_amount(total_amount, "montant total")
    remaining = (
        total if remaining_amount is None else validate_amount(remaining_amount, "reste dû")
    )
    _check_remaining_amount(total, remaining)

    contract = Contract(
        client=client,
        total_amount=total,
        remaining_amount=remaining,
        is_signed=False,
    )
    repositories.add(session, contract)
    session.commit()
    return contract


def get_contract_to_update(
    session: Session, current_employee: Employee, contract_id: int
) -> Contract:
    """Retourne le contrat à modifier, si l'employé connecté en a le droit.

    La gestion modifie tous les contrats ; un commercial, seulement ceux de ses clients.
    """
    require_permission(current_employee, "update_contract")
    contract = repositories.get_contract_by_id(session, contract_id)
    if contract is None:
        raise NotFoundError("Contrat introuvable.")
    is_sales = current_employee.department.name == SALES
    if is_sales and contract.client.sales_contact_id != current_employee.id:
        raise PermissionDeniedError(
            "Vous ne pouvez modifier que les contrats de vos clients."
        )
    return contract


def update_contract(
    session: Session,
    current_employee: Employee,
    contract_id: int,
    *,
    client_id: Optional[int] = None,
    total_amount: Optional[str] = None,
    remaining_amount: Optional[str] = None,
    is_signed: Optional[bool] = None,
) -> Contract:
    """Modifie les champs fournis d'un contrat ; None conserve la valeur actuelle.

    Toutes les valeurs sont validées avant la moindre modification (tout ou rien).
    Un contrat qui a déjà un événement doit rester signé et garder son client.
    """
    contract = get_contract_to_update(session, current_employee, contract_id)
    has_event = contract.event is not None

    new_client = contract.client
    if client_id is not None and client_id != contract.client_id:
        if has_event:
            raise ValidationError(
                "Ce contrat a déjà un événement : son client ne peut plus changer."
            )
        new_client = repositories.get_client_by_id(session, client_id)
        if new_client is None:
            raise NotFoundError("Client introuvable.")
        is_sales = current_employee.department.name == SALES
        if is_sales and new_client.sales_contact_id != current_employee.id:
            raise PermissionDeniedError(
                "Vous ne pouvez rattacher un contrat qu'à vos propres clients."
            )

    new_total = (
        contract.total_amount
        if total_amount is None
        else validate_amount(total_amount, "montant total")
    )
    new_remaining = (
        contract.remaining_amount
        if remaining_amount is None
        else validate_amount(remaining_amount, "reste dû")
    )
    _check_remaining_amount(new_total, new_remaining)

    new_signed = contract.is_signed if is_signed is None else is_signed
    just_signed = not contract.is_signed and new_signed
    if has_event and not new_signed:
        raise ValidationError("Ce contrat a déjà un événement : il doit rester signé.")

    contract.client = new_client
    contract.total_amount = new_total
    contract.remaining_amount = new_remaining
    contract.is_signed = new_signed
    session.commit()

    if just_signed:
        sentry_logger.info(
            "Contrat signé : id={contract_id}",
            contract_id=contract.id,
        )

    return contract


def _get_event_contract(
    session: Session, current_employee: Employee, contract_id: int
) -> Contract:
    """Retourne le contrat, si le commercial connecté peut y rattacher un événement.

    Le contrat doit appartenir à l'un de ses clients, être signé et ne pas
    déjà avoir d'événement. Lève ValidationError sinon.
    """
    contract = repositories.get_contract_by_id(session, contract_id)
    if contract is None:
        raise ValidationError("Contrat introuvable.")
    if contract.client.sales_contact_id != current_employee.id:
        raise ValidationError("Ce contrat n'appartient pas à l'un de vos clients.")
    if not contract.is_signed:
        raise ValidationError("Ce contrat n'est pas encore signé.")
    if contract.event is not None:
        raise ValidationError("Ce contrat a déjà un événement.")
    return contract


def check_event_contract(
    session: Session, current_employee: Employee, value: str
) -> Contract:
    """Valide un identifiant de contrat saisi et retourne le contrat correspondant."""
    return _get_event_contract(session, current_employee, validate_id(value))


def list_contracts_awaiting_event(
    session: Session, current_employee: Employee
) -> list[Contract]:
    """Retourne les contrats signés et sans événement des clients du commercial."""
    require_permission(current_employee, "create_event")
    return [
        contract
        for contract in repositories.get_all_contracts(session)
        if contract.client.sales_contact_id == current_employee.id
        and contract.is_signed
        and contract.event is None
    ]


def check_start_date(value: str) -> datetime:
    """Valide une date de début saisie : elle doit être dans le futur."""
    start_date = validate_datetime(value, "date de début")
    if start_date <= datetime.now(PARIS):
        raise ValidationError("La date de début doit être dans le futur.")
    return start_date


def check_end_date(value: str, start_date: datetime) -> datetime:
    """Valide une date de fin saisie : elle ne peut pas précéder la date de début."""
    end_date = validate_datetime(value, "date de fin")
    if end_date < start_date:
        raise ValidationError(
            "La date de fin ne peut pas précéder la date de début."
        )
    return end_date


def create_event(
    session: Session,
    current_employee: Employee,
    *,
    contract_id: int,
    name: str,
    start_date: str,
    end_date: str,
    location: str,
    attendees: str,
    notes: Optional[str] = None,
) -> Event:
    """Crée un événement pour un contrat signé d'un client du commercial connecté.

    L'événement est créé sans support : la gestion l'attribuera ensuite.
    Lève PermissionDeniedError si l'employé n'est pas commercial,
    et ValidationError si le contrat ou une donnée saisie est refusé.
    """
    require_permission(current_employee, "create_event")
    contract = _get_event_contract(session, current_employee, contract_id)
    start = check_start_date(start_date)

    event = Event(
        contract=contract,
        name=validate_event_name(name),
        start_date=start,
        end_date=check_end_date(end_date, start),
        location=validate_location(location),
        attendees=validate_attendees(attendees),
        notes=None if notes is None else validate_notes(notes),
        support_contact=None,
    )
    repositories.add(session, event)
    session.commit()
    return event


def get_event_to_assign(
    session: Session, current_employee: Employee, event_id: int
) -> Event:
    """Retourne l'événement auquel attribuer un support (réservé à la gestion).

    Lève PermissionDeniedError si l'action est interdite,
    et NotFoundError si l'événement n'existe pas.
    """
    require_permission(current_employee, "assign_support")
    event = repositories.get_event_by_id(session, event_id)
    if event is None:
        raise NotFoundError("Événement introuvable.")
    return event


def list_support_employees(
    session: Session, current_employee: Employee
) -> list[Employee]:
    """Retourne les collaborateurs du support, à qui confier un événement."""
    require_permission(current_employee, "assign_support")
    return repositories.get_employees_by_department(session, SUPPORT)


def _get_support_employee(session: Session, employee_id: int) -> Employee:
    """Retourne le collaborateur ayant cet identifiant, s'il fait partie du support."""
    employee = repositories.get_employee_by_id(session, employee_id)
    if employee is None or employee.department.name != SUPPORT:
        raise ValidationError(
            "Choisissez l'identifiant d'un collaborateur du support de la liste."
        )
    return employee


def check_support_contact(session: Session, value: str) -> Employee:
    """Valide un identifiant saisi et retourne le collaborateur du support."""
    return _get_support_employee(session, validate_id(value))


def assign_support(
    session: Session, current_employee: Employee, event_id: int, support_contact_id: int
) -> Event:
    """Attribue (ou change) le collaborateur du support d'un événement (gestion)."""
    event = get_event_to_assign(session, current_employee, event_id)
    event.support_contact = _get_support_employee(session, support_contact_id)
    session.commit()
    return event


def update_event(
    session: Session,
    current_employee: Employee,
    event_id: int,
    *,
    name: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    location: Optional[str] = None,
    attendees: Optional[str] = None,
    notes: Optional[str] = None,
) -> Event:
    """Modifie un événement attribué au support connecté.

    None conserve la valeur actuelle.
    Pour les notes, "-" permet de les effacer.
    Toutes les valeurs sont validées avant modification.
    """
    event = get_event_to_update(session, current_employee, event_id)

    # On valide d'abord toutes les valeurs, avant de modifier l'événement.
    new_name = event.name if name is None else validate_event_name(name)
    new_start = event.start_date if start_date is None else check_start_date(start_date)
    new_end = (
        event.end_date if end_date is None
        else validate_datetime(end_date, "date de fin")
    )
    if new_end < new_start:
        raise ValidationError("La date de fin ne peut pas précéder la date de début.")

    new_location = event.location if location is None else validate_location(location)
    new_attendees = (
        event.attendees if attendees is None else validate_attendees(attendees)
    )
    new_notes = event.notes
    if notes is not None:
        new_notes = None if notes.strip() == "-" else validate_notes(notes)

    event.name = new_name
    event.start_date = new_start
    event.end_date = new_end
    event.location = new_location
    event.attendees = new_attendees
    event.notes = new_notes

    session.commit()
    return event


def get_event_to_update(
    session: Session, current_employee: Employee, event_id: int
) -> Event:
    """Retourne un événement si le support connecté peut le modifier."""
    require_permission(current_employee, "update_event")

    event = repositories.get_event_by_id(session, event_id)
    if event is None:
        raise NotFoundError("Événement introuvable.")

    if event.support_contact_id != current_employee.id:
        raise PermissionDeniedError(
            "Vous ne pouvez modifier que vos propres événements."
        )

    return event


def change_password(
    session: Session,
    current_employee: Employee,
    current_password: str,
    new_password: str,
) -> None:
    """Permet au collaborateur connecté de changer son mot de passe."""
    if not verify_password(current_employee.password_hash, current_password):
        raise ValidationError("Mot de passe actuel incorrect.")

    validate_password(new_password)

    if verify_password(current_employee.password_hash, new_password):
        raise ValidationError(
            "Le nouveau mot de passe doit être différent de l'ancien."
        )

    current_employee.password_hash = hash_password(new_password)
    current_employee.must_change_password = False
    session.commit()


def reset_password(
    session: Session,
    current_employee: Employee,
    employee_id: int,
) -> str:
    """Réinitialise le mot de passe d'un collaborateur (gestion uniquement)."""
    require_permission(current_employee, "reset_password")

    employee = repositories.get_employee_by_id(session, employee_id)

    if employee is None:
        raise NotFoundError("Collaborateur introuvable.")

    if employee.employee_number == PLACEHOLDER_NUMBER:
        raise PermissionDeniedError(
            "Le collaborateur temporaire ne peut pas être réinitialisé."
        )

    if employee.id == current_employee.id:
        raise PermissionDeniedError(
            "Vous ne pouvez pas réinitialiser votre propre mot de passe."
        )

    temporary_password = secrets.token_urlsafe(24)

    employee.password_hash = hash_password(temporary_password)
    employee.must_change_password = True

    session.commit()

    return temporary_password
