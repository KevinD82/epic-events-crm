"""Point d'entrée de l'application CRM Epic Events.

Usage : python epicevents.py <commande> [arguments]
"""

import os
import sys
from getpass import getpass

import sentry_sdk
from dotenv import load_dotenv
from rich.console import Console
from rich.table import Table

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
from crm.prompts import prompt_field, prompt_optional_field, prompt_password
from crm.validators import (
    DATETIME_FORMAT,
    ValidationError,
    validate_amount,
    validate_attendees,
    validate_choice,
    validate_company_name,
    validate_datetime,
    validate_event_name,
    validate_full_name,
    validate_id,
    validate_location,
    validate_notes,
    validate_phone,
)

console = Console()

DEPARTMENT_CHOICES = ", ".join(sorted(ALL_DEPARTMENTS))


def init_sentry() -> None:
    """Initialise Sentry si une DSN est configurée."""
    load_dotenv()
    dsn = os.getenv("SENTRY_DSN")

    if dsn:
        sentry_sdk.init(
            dsn=dsn,
            traces_sample_rate=0,
        )


def _validate_department(value: str) -> str:
    """Valide un nom de département saisi au clavier."""
    return validate_choice(value, "département", ALL_DEPARTMENTS)


def _validate_yes_no(value: str) -> str:
    """Valide une réponse oui/non saisie au clavier."""
    return validate_choice(value, "réponse", ("oui", "non"))


def login() -> None:
    """Demande les identifiants et connecte l'utilisateur."""
    email = input("Email : ")
    password = getpass("Mot de passe : ", echo_char="*")
    with SessionLocal() as session:
        employee = authenticate(session, email, password)
        save_token(create_access_token(employee.id, employee.password_hash))
        department = employee.department.name
        print(f"Connecté en tant que {employee.full_name} ({department}).")
        if employee.must_change_password:
            print("Mot de passe temporaire : utilisez immédiatement change-password.")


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


def change_password() -> None:
    """Permet au collaborateur connecté de changer son mot de passe."""
    with SessionLocal() as session:
        employee = require_authentication(session, allow_password_change=True)

        current_password = getpass("Mot de passe actuel : ", echo_char="*")
        new_password = prompt_password()

        services.change_password(
            session,
            employee,
            current_password,
            new_password,
        )
        # Le nouveau mot de passe invalide le JWT précédent : renouvellement ici.
        save_token(create_access_token(employee.id, employee.password_hash))
        print("Mot de passe modifié avec succès.")


def clients() -> None:
    """Affiche tous les clients."""
    with SessionLocal() as session:
        employee = require_authentication(session)
        all_clients = services.list_clients(session, employee)

        if not all_clients:
            console.print("Aucun client.")
            return

        table = Table(title="Liste des clients")

        table.add_column("N°")
        table.add_column("Nom")
        table.add_column("Entreprise")
        table.add_column("Email")
        table.add_column("Téléphone")
        table.add_column("Commercial")

        for client in all_clients:
            table.add_row(
                str(client.id),
                client.full_name,
                client.company_name,
                client.email,
                client.phone,
                client.sales_contact.full_name,
            )

        console.print(table)


def contracts(unsigned: bool = False, unpaid: bool = False) -> None:
    """Affiche tous les contrats."""
    with SessionLocal() as session:
        employee = require_authentication(session)
        all_contracts = services.list_contracts(session, employee)

        if unsigned:
            all_contracts = [c for c in all_contracts if not c.is_signed]
        if unpaid:
            all_contracts = [c for c in all_contracts if c.remaining_amount > 0]

        if not all_contracts:
            console.print("Aucun contrat.")
            return

        table = Table(title="Liste des contrats")

        table.add_column("N°")
        table.add_column("Client")
        table.add_column("Statut")
        table.add_column("Total")
        table.add_column("Reste dû")
        table.add_column("Commercial")

        for contract in all_contracts:
            status = "Signé" if contract.is_signed else "Non signé"

            table.add_row(
                str(contract.id),
                contract.client.full_name,
                status,
                f"{contract.total_amount} €",
                f"{contract.remaining_amount} €",
                contract.sales_contact.full_name,
            )

        console.print(table)


def events(unassigned: bool = False, mine: bool = False) -> None:
    """Affiche tous les événements."""
    with SessionLocal() as session:
        employee = require_authentication(session)
        all_events = services.list_events(session, employee)

        if unassigned:
            # Seule la gestion peut rechercher les événements à attribuer.
            require_permission(employee, "assign_support")
            all_events = [e for e in all_events if e.support_contact is None]
        if mine:
            # Seul le support peut consulter le filtre de ses affectations.
            require_permission(employee, "update_event")
            all_events = [
                e for e in all_events
                if e.support_contact is not None and e.support_contact.id == employee.id
            ]

        if not all_events:
            console.print("Aucun événement.")
            return

        table = Table(title="Liste des événements")

        table.add_column("N°")
        table.add_column("Événement")
        table.add_column("Client")
        table.add_column("Début")
        table.add_column("Fin")
        table.add_column("Lieu")
        table.add_column("Participants")
        table.add_column("Support")

        for event in all_events:
            start = event.start_date.astimezone().strftime(DATETIME_FORMAT)
            end = event.end_date.astimezone().strftime(DATETIME_FORMAT)

            support = event.support_contact
            support_name = support.full_name if support else "Non assigné"

            table.add_row(
                str(event.id),
                event.name,
                event.client.full_name,
                start,
                end,
                event.location,
                str(event.attendees),
                support_name,
            )

        console.print(table)


def employees() -> None:
    """Affiche tous les collaborateurs (réservé à la gestion)."""
    with SessionLocal() as session:
        current_employee = require_authentication(session)
        all_employees = services.list_employees(session, current_employee)

        if not all_employees:
            console.print("Aucun collaborateur.")
            return

        table = Table(title="Liste des collaborateurs")

        table.add_column("N°")
        table.add_column("Matricule")
        table.add_column("Nom")
        table.add_column("Email")
        table.add_column("Département")

        for employee in all_employees:
            table.add_row(
                str(employee.id),
                employee.employee_number,
                employee.full_name,
                employee.email,
                employee.department.name,
            )

        console.print(table)


def create_employee() -> None:
    """Crée un collaborateur (réservé à la gestion)."""
    with SessionLocal() as session:
        current_employee = require_authentication(session)
        require_permission(current_employee, "create_employee")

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
            f"Département ({DEPARTMENT_CHOICES})", _validate_department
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


def _print_released(moved_clients: int, freed_events: int) -> None:
    """Affiche les clients et événements libérés par un changement de rôle."""
    if moved_clients:
        print(f"{moved_clients} client(s) rattaché(s) au collaborateur temporaire.")
    if freed_events:
        print(f"{freed_events} événement(s) désormais sans support.")


def update_employee(employee_id: str) -> None:
    """Modifie un collaborateur (réservé à la gestion)."""
    with SessionLocal() as session:
        current_employee = require_authentication(session)
        identifier = validate_id(employee_id)
        employee = services.get_employee_to_update(session, current_employee, identifier)
        print(f"Modification de {employee.full_name}")
        print("(laisser vide pour conserver la valeur actuelle)")

        employee_number = prompt_optional_field(
            "Numéro d'employé",
            employee.employee_number,
            lambda value: services.check_employee_number_available(
                session, value, exclude_id=identifier
            ),
        )
        full_name = prompt_optional_field(
            "Nom complet", employee.full_name, validate_full_name
        )
        email = prompt_optional_field(
            "Email",
            employee.email,
            lambda value: services.check_employee_email_available(
                session, value, exclude_id=identifier
            ),
        )
        department_name = None
        if employee.id == current_employee.id:
            print("Département : vous ne pouvez pas modifier votre propre département.")
        else:
            department_name = prompt_optional_field(
                f"Département ({DEPARTMENT_CHOICES})",
                employee.department.name,
                _validate_department,
            )

        updated, moved_clients, freed_events = services.update_employee(
            session,
            current_employee,
            identifier,
            employee_number=employee_number,
            full_name=full_name,
            email=email,
            department_name=department_name,
        )
        print(f"Collaborateur {updated.full_name} modifié.")
        _print_released(moved_clients, freed_events)


def delete_employee(employee_id: str) -> None:
    """Supprime un collaborateur (réservé à la gestion), après confirmation."""
    with SessionLocal() as session:
        current_employee = require_authentication(session)
        identifier = validate_id(employee_id)
        employee = services.get_employee_to_delete(session, current_employee, identifier)
        name = employee.full_name
        print(f"Suppression de {name} ({employee.department.name}).")

        answer = prompt_field("Confirmer la suppression ? (oui/non)", _validate_yes_no)
        if answer == "non":
            print("Suppression annulée.")
            return

        moved_clients, freed_events = services.delete_employee(
            session, current_employee, identifier
        )
        print(f"Collaborateur {name} supprimé.")
        _print_released(moved_clients, freed_events)


def create_client() -> None:
    """Crée un client rattaché au commercial connecté."""
    with SessionLocal() as session:
        current_employee = require_authentication(session)
        require_permission(current_employee, "create_client")

        full_name = prompt_field("Nom complet", validate_full_name)
        email = prompt_field(
            "Email",
            lambda value: services.check_client_email_available(session, value),
        )
        phone = prompt_field("Téléphone", validate_phone)
        company_name = prompt_field("Entreprise", validate_company_name)

        client = services.create_client(
            session,
            current_employee,
            full_name=full_name,
            email=email,
            phone=phone,
            company_name=company_name,
        )
        print(f"Client {client.full_name} créé (identifiant {client.id}).")


def update_client(client_id: str) -> None:
    """Modifie un client du commercial connecté."""
    with SessionLocal() as session:
        current_employee = require_authentication(session)
        identifier = validate_id(client_id)
        client = services.get_client_to_update(session, current_employee, identifier)
        print(f"Modification de {client.full_name}")
        print("(laisser vide pour conserver la valeur actuelle)")

        full_name = prompt_optional_field(
            "Nom complet", client.full_name, validate_full_name
        )
        email = prompt_optional_field(
            "Email",
            client.email,
            lambda value: services.check_client_email_available(
                session, value, exclude_id=identifier
            ),
        )
        phone = prompt_optional_field("Téléphone", client.phone, validate_phone)
        company_name = prompt_optional_field(
            "Entreprise", client.company_name, validate_company_name
        )

        updated = services.update_client(
            session,
            current_employee,
            identifier,
            full_name=full_name,
            email=email,
            phone=phone,
            company_name=company_name,
        )
        print(f"Client {updated.full_name} modifié.")


def reassign_client(client_id: str) -> None:
    """Attribue un client à un autre commercial (réservé à la gestion)."""
    with SessionLocal() as session:
        current_employee = require_authentication(session)
        identifier = validate_id(client_id)
        client = services.get_client_to_reassign(session, current_employee, identifier)
        current_sales = client.sales_contact.full_name
        print(f"Client {client.full_name}, commercial actuel : {current_sales}")
        print("Commerciaux disponibles :")
        for sales in services.list_available_sales_contacts(session, current_employee):
            print(f"  n°{sales.id} | {sales.full_name}")

        new_sales = prompt_field(
            "Identifiant du nouveau commercial",
            lambda value: services.check_sales_contact(session, value),
        )
        updated = services.reassign_client(
            session, current_employee, identifier, new_sales.id
        )
        print(f"Client {updated.full_name} attribué à {updated.sales_contact.full_name}.")


def create_contract() -> None:
    """Crée un contrat non signé pour un client (réservé à la gestion)."""
    with SessionLocal() as session:
        current_employee = require_authentication(session)
        require_permission(current_employee, "create_contract")

        client = prompt_field(
            "Identifiant du client",
            lambda value: services.check_client(session, value),
        )
        print(f"Client : {client.full_name} ({client.company_name})")
        total_amount = prompt_field(
            "Montant total",
            lambda value: str(validate_amount(value, "montant total")),
        )
        remaining_amount = prompt_optional_field(
            "Reste dû (vide = montant total)",
            total_amount,
            lambda value: str(validate_amount(value, "reste dû")),
        )

        contract = services.create_contract(
            session,
            current_employee,
            client_id=client.id,
            total_amount=total_amount,
            remaining_amount=remaining_amount,
        )
        total, remaining = contract.total_amount, contract.remaining_amount
        print(f"Contrat n°{contract.id} créé pour {client.full_name}, non signé.")
        print(f"    total {total} €, reste dû {remaining} €")


def update_contract(contract_id: str) -> None:
    """Modifie un contrat (gestion : tous ; commercial : ceux de ses clients)."""
    with SessionLocal() as session:
        current_employee = require_authentication(session)
        identifier = validate_id(contract_id)
        contract = services.get_contract_to_update(
            session, current_employee, identifier
        )
        print(f"Modification du contrat n°{contract.id} ({contract.client.full_name})")
        print("(laisser vide pour conserver la valeur actuelle)")

        client = prompt_optional_field(
            "Identifiant du client",
            str(contract.client_id),
            lambda value: services.check_client(session, value),
        )
        total_amount = prompt_optional_field(
            "Montant total",
            str(contract.total_amount),
            lambda value: str(validate_amount(value, "montant total")),
        )
        remaining_amount = prompt_optional_field(
            "Reste dû",
            str(contract.remaining_amount),
            lambda value: str(validate_amount(value, "reste dû")),
        )
        signed = prompt_optional_field(
            "Signé (oui/non)",
            "oui" if contract.is_signed else "non",
            _validate_yes_no,
        )

        updated = services.update_contract(
            session,
            current_employee,
            identifier,
            client_id=None if client is None else client.id,
            total_amount=total_amount,
            remaining_amount=remaining_amount,
            is_signed=None if signed is None else signed == "oui",
        )
        status = "signé" if updated.is_signed else "non signé"
        print(f"Contrat n°{updated.id} modifié ({status}).")


def create_event() -> None:
    """Crée un événement pour un contrat signé d'un client du commercial connecté."""
    with SessionLocal() as session:
        current_employee = require_authentication(session)
        awaiting = services.list_contracts_awaiting_event(session, current_employee)
        if not awaiting:
            print("Aucun contrat signé sans événement parmi vos clients.")
            return
        print("Contrats signés sans événement :")
        for contract in awaiting:
            print(f"  n°{contract.id} | {contract.client.full_name}")

        contract = prompt_field(
            "Identifiant du contrat",
            lambda value: services.check_event_contract(
                session, current_employee, value
            ),
        )
        name = prompt_field("Nom de l'événement", validate_event_name)
        start = prompt_field(
            "Date de début (JJ/MM/AAAA HH:MM)", services.check_start_date
        )
        end = prompt_field(
            "Date de fin (JJ/MM/AAAA HH:MM)",
            lambda value: services.check_end_date(value, start),
        )
        location = prompt_field("Lieu", validate_location)
        attendees = prompt_field(
            "Nombre de participants",
            lambda value: str(validate_attendees(value)),
        )
        notes = prompt_field("Notes (facultatif, Entrée pour passer)", validate_notes)

        event = services.create_event(
            session,
            current_employee,
            contract_id=contract.id,
            name=name,
            start_date=start.strftime(DATETIME_FORMAT),
            end_date=end.strftime(DATETIME_FORMAT),
            location=location,
            attendees=attendees,
            notes=notes,
        )
        print(f"Événement {event.name} créé (identifiant {event.id}).")


def assign_support(event_id: str) -> None:
    """Attribue un collaborateur du support à un événement (gestion)."""
    with SessionLocal() as session:
        current_employee = require_authentication(session)
        identifier = validate_id(event_id)
        event = services.get_event_to_assign(session, current_employee, identifier)
        support = event.support_contact
        support_name = support.full_name if support else "non assigné"
        print(f"Événement {event.name} (client : {event.client.full_name})")
        print(f"Support actuel : {support_name}")

        support_employees = services.list_support_employees(session, current_employee)
        if not support_employees:
            print("Aucun collaborateur dans le département support.")
            return
        print("Collaborateurs du support :")
        for employee in support_employees:
            print(f"  n°{employee.id} | {employee.full_name}")

        new_support = prompt_field(
            "Identifiant du collaborateur du support",
            lambda value: services.check_support_contact(session, value),
        )
        updated = services.assign_support(
            session, current_employee, identifier, new_support.id
        )
        support_name = updated.support_contact.full_name
        print(f"Événement {updated.name} confié à {support_name}.")


def update_event(event_id: str) -> None:
    """Modifie un événement attribué au support connecté."""
    with SessionLocal() as session:
        current_employee = require_authentication(session)
        identifier = validate_id(event_id)

        event = services.get_event_to_update(
            session, current_employee, identifier
        )

        print(f"Modification de l'événement n°{event.id}")
        print("(laisser vide pour conserver la valeur actuelle)")

        name = prompt_optional_field(
            "Nom", event.name, validate_event_name
        )

        start_date = prompt_optional_field(
            "Date de début (JJ/MM/AAAA HH:MM)",
            event.start_date.strftime(DATETIME_FORMAT),
            lambda value: services.check_start_date(value).strftime(
                DATETIME_FORMAT
            ),
        )

        end_date = prompt_optional_field(
            "Date de fin (JJ/MM/AAAA HH:MM)",
            event.end_date.strftime(DATETIME_FORMAT),
            lambda value: validate_datetime(
                value, "date de fin"
            ).strftime(DATETIME_FORMAT),
        )

        location = prompt_optional_field(
            "Lieu", event.location, validate_location
        )

        attendees = prompt_optional_field(
            "Nombre de participants",
            str(event.attendees),
            lambda value: str(validate_attendees(value)),
        )

        notes = prompt_optional_field(
            "Notes (tapez - pour effacer)",
            event.notes or "aucune",
            lambda value: "-" if value.strip() == "-" else validate_notes(value),
        )

        updated = services.update_event(
            session,
            current_employee,
            identifier,
            name=name,
            start_date=start_date,
            end_date=end_date,
            location=location,
            attendees=attendees,
            notes=notes,
        )

        print(f"Événement n°{updated.id} modifié.")


def reset_password(employee_id: str) -> None:
    """Génère un mot de passe temporaire (réservé à la gestion)."""
    with SessionLocal() as session:
        manager = require_authentication(session)
        identifier = validate_id(employee_id)
        temporary = services.reset_password(session, manager, identifier)
        print("Mot de passe temporaire (affiché une seule fois) :", temporary)
        print("Transmettez-le au collaborateur par un canal sécurisé.")
        print("Il devra exécuter change-password lors de sa connexion.")


COMMANDS = {
    "login": (login, ()),
    "logout": (logout, ()),
    "change-password": (change_password, ()),
    "reset-password": (reset_password, ("id",)),
    "whoami": (whoami, ()),
    "clients": (clients, ()),
    "contracts": (contracts, ()),
    "events": (events, ()),
    "employees": (employees, ()),
    "create-employee": (create_employee, ()),
    "update-employee": (update_employee, ("id",)),
    "delete-employee": (delete_employee, ("id",)),
    "create-client": (create_client, ()),
    "update-client": (update_client, ("id",)),
    "reassign-client": (reassign_client, ("id",)),
    "create-contract": (create_contract, ()),
    "update-contract": (update_contract, ("id",)),
    "create-event": (create_event, ()),
    "assign-support": (assign_support, ("id",)),
    "update-event": (update_event, ("id",)),
}

EXPECTED_ERRORS = (
    AuthenticationError,
    PermissionDeniedError,
    ValidationError,
    services.NotFoundError,
)


def print_usage() -> None:
    """Affiche la façon d'utiliser le programme et la liste des commandes."""
    print("Usage : python epicevents.py <commande> [arguments]")
    print("Commandes disponibles :")
    for name, (_, arguments) in COMMANDS.items():
        suffix = ""
        if name == "contracts":
            suffix = " [--unsigned | --unpaid]"
        elif name == "events":
            suffix = " [--unassigned | --mine]"
        print("  " + " ".join([name] + [f"<{argument}>" for argument in arguments]) + suffix)


# Options autorisées pour les commandes de consultation.
FILTER_OPTIONS = {
    "contracts": {"--unsigned": "unsigned", "--unpaid": "unpaid"},
    "events": {"--unassigned": "unassigned", "--mine": "mine"},
}


def main(argv: list[str]) -> int:
    """Exécute une commande et retourne 0, 1 (erreur) ou 2 (usage incorrect)."""
    if len(argv) < 2 or argv[1] not in COMMANDS:
        print_usage()
        return 2

    name = argv[1]
    command, arguments = COMMANDS[name]
    values = argv[2:]
    filter_name = None

    # Un seul filtre facultatif est autorisé à la fois.
    if name in FILTER_OPTIONS and len(values) == 1:
        filter_name = FILTER_OPTIONS[name].get(values[0])
        if filter_name is not None:
            values = []

    if len(values) != len(arguments):
        print_usage()
        return 2

    try:
        if filter_name is not None:
            command(**{filter_name: True})
        else:
            command(*values)

    except EXPECTED_ERRORS as error:
        print(f"Erreur : {error}")
        return 1

    except (KeyboardInterrupt, EOFError):
        print("\nOpération annulée.")
        return 130

    except Exception as error:
        # Envoie uniquement les erreurs inattendues à Sentry.
        sentry_sdk.capture_exception(error)
        sentry_sdk.flush(timeout=5)
        print("Une erreur inattendue est survenue.")
        return 1

    return 0


if __name__ == "__main__":
    init_sentry()
    sys.exit(main(sys.argv))