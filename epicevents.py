"""Point d'entrée de l'application CRM Epic Events.

Usage : python epicevents.py <commande>
"""

import sys
from getpass import getpass

from crm.auth import (
    AuthenticationError,
    authenticate,
    create_access_token,
    delete_token,
    require_authentication,
    save_token,
)
from crm.database import SessionLocal
from crm.permissions import PermissionDeniedError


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


COMMANDS = {
    "login": login,
    "logout": logout,
    "whoami": whoami,
}


def print_usage() -> None:
    """Affiche la façon d'utiliser le programme et la liste des commandes."""
    print("Usage : python epicevents.py <commande>")
    print("Commandes disponibles : " + ", ".join(COMMANDS))


def main(argv: list[str]) -> int:
    """Lance la commande demandée et retourne le code de sortie du programme."""
    if len(argv) != 2 or argv[1] not in COMMANDS:
        print_usage()
        return 2
    command = COMMANDS[argv[1]]
    try:
        command()
    except (AuthenticationError, PermissionDeniedError) as error:
        print(f"Erreur : {error}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))