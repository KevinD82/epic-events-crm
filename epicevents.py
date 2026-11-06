"""Point d'entrée de l'application CRM Epic Events.

Usage : python epicevents.py <commande>
"""

import sys
from getpass import getpass

from crm import services
from crm.auth import (
    AuthenticationError,
    authenticate,
    create_access_token,
    delete_token,
    require_authentication,
    save_token,
)
from crm.database import SessionLocal
from crm.permissions import ALL_DEPARTMENTS, PermissionDeniedError, require_permission
from crm.prompts import prompt_field, prompt_password
from crm.validators import ValidationError, validate_choice, validate_full_name
from crm.validators import (
    ValidationError,
    validate_choice,
    validate_full_name,
)

DATE_FORMAT = "%d/%m/%Y %H:%M"


def login() -> None:
    """Demande les identifiants et connecte l'utilisateur."""
    email = input("Email : ")
    password = getpass("Mot de passe : ")
    with SessionLocal() as session:
        employee = authenticate(session, email, password)
        save_token(create_access_token(employee.id))
        department = employee.department.name
        print(f"Connecté en tant que {employee.full_name} ({department}).")


def logout() -> None:
    """Déconnecte l'utilisateur en supprimant son jeton."""
    delete_token()
    print("Vous êtes déconnecté.")


def whoami() -> None:
    """Affiche l'utilisateur connecté."""
    with SessionLocal() as session:
        employee = require_authentication(session)
        department = employee.department.name
        print(f"{employee.full_name} ({employee.email}), département {department}.")


def clients() -> None:
    """Affiche tous les clients."""
    with SessionLocal() as session:
        employee = require_authentication(session)
        all_clients = services.list_clients(session, employee)
        if not all_clients:
            print("Aucun client.")
        for client in all_clients:
            sales = client.sales_contact.full_name
            print(f"{client.full_name} | {client.company_name} | {client.email}")
            print(f"    {client.phone} | commercial : {sales}")


def contracts() -> None:
    """Affiche tous les contrats."""
    with SessionLocal() as session:
        employee = require_authentication(session)
        all_contracts = services.list_contracts(session, employee)
        if not all_contracts:
            print("Aucun contrat.")
        for contract in all_contracts:
            status = "signé" if contract.is_signed else "non signé"
            total, remaining = contract.total_amount, contract.remaining_amount
            sales = contract.sales_contact.full_name
            print(f"Contrat n°{contract.id} | {contract.client.full_name} | {status}")
            print(f"    total {total} €, reste dû {remaining} € | commercial : {sales}")


def events() -> None:
    """Affiche tous les événements."""
    with SessionLocal() as session:
        employee = require_authentication(session)
        all_events = services.list_events(session, employee)
        if not all_events:
            print("Aucun événement.")
        for event in all_events:
            start = event.start_date.astimezone().strftime(DATE_FORMAT)
            end = event.end_date.astimezone().strftime(DATE_FORMAT)
            support = event.support_contact
            support_name = support.full_name if support else "non assigné"
            print(f"{event.name} | client : {event.client.full_name}")
            print(f"    du {start} au {end} | {event.location}")
            print(f"    {event.attendees} participants | support : {support_name}")


def create_employee() -> None:
    """Crée un collaborateur (réservé à la gestion)."""
    with SessionLocal() as session:
        current_employee = require_authentication(session)
        require_permission(current_employee, "create_employee")
        choices = ", ".join(sorted(ALL_DEPARTMENTS))

        employee_number = prompt_field(
            "Numéro d'employé",
            lambda value: services.check_employee_number_available(session, value),
        )
        full_name = prompt_field("Nom complet", validate_full_name)
        email = prompt_field(
            "Email",
            lambda value: services.check_employee_email_available(session, value),
        )
        department_name = prompt_field(
            f"Département ({choices})",
            lambda value: validate_choice(value, "département", ALL_DEPARTMENTS),
        )
        password = prompt_password()

        employee = services.create_employee(
            session,
            current_employee,
            employee_number=employee_number,
            full_name=full_name,
            email=email,
            department_name=department_name,
            password=password,
        )
        print(f"Collaborateur {employee.full_name} créé (identifiant {employee.id}).")


COMMANDS = {
    "login": (login, ()),
    "logout": (logout, ()),
    "whoami": (whoami, ()),
    "clients": (clients, ()),
    "contracts": (contracts, ()),
    "events": (events, ()),
    "create-employee": (create_employee, ()),
}

def print_usage() -> None:
    """Affiche la façon d'utiliser le programme et la liste des commandes."""
    print("Usage : python epicevents.py <commande> [arguments]")
    print("Commandes disponibles :")
    for name, (_, arguments) in COMMANDS.items():
        print("  " + " ".join([name] + [f"<{argument}>" for argument in arguments]))


def main(argv: list[str]) -> int:
    """Lance la commande demandée et retourne le code de sortie du programme."""
    if len(argv) < 2 or argv[1] not in COMMANDS:
        print_usage()
        return 2
    command, arguments = COMMANDS[argv[1]]
    values = argv[2:]
    if len(values) != len(arguments):
        print_usage()
        return 2
    try:
        command(*values)
    except (AuthenticationError, PermissionDeniedError, ValidationError) as error:
        print(f"Erreur : {error}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))