"""Saisies au clavier communes à toutes les commandes (couche Vue)."""

from collections.abc import Callable
from getpass import getpass

from crm.validators import validate_password


def prompt_field(label: str, validator: Callable[[str], str]) -> str:
    """Demande une saisie visible jusqu'à ce qu'elle soit acceptée par le validateur."""
    while True:
        try:
            return validator(input(f"{label} : "))
        except ValueError as error:
            print(f"Erreur : {error}")


def prompt_password() -> str:
    """Demande un mot de passe masqué, deux fois, jusqu'à ce qu'il soit valide."""
    while True:
        password = getpass("Mot de passe : ")
        try:
            validate_password(password)
        except ValueError as error:
            print(f"Erreur : {error}")
            continue
        confirmation = getpass("Confirmez le mot de passe : ")
        if password != confirmation:
            print("Erreur : les deux mots de passe ne correspondent pas.")
            continue
        return password