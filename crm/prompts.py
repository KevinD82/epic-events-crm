"""Saisies au clavier communes à toutes les commandes (couche Vue)."""

from collections.abc import Callable
from getpass import getpass
from typing import Optional, TypeVar

T = TypeVar("T")

from crm.validators import validate_password


def prompt_field(label: str, validator: Callable[[str], T]) -> T:
    """Demande une saisie visible jusqu'à ce qu'elle soit acceptée par le validateur."""
    while True:
        try:
            return validator(input(f"{label} : "))
        except ValueError as error:
            print(f"Erreur : {error}")


def prompt_password() -> str:
    """Demande un mot de passe masqué, deux fois, jusqu'à ce qu'il soit valide."""
    while True:
        password = getpass("Mot de passe : ", echo_char="*")
        try:
            validate_password(password)
        except ValueError as error:
            print(f"Erreur : {error}")
            continue
        confirmation = getpass("Confirmez le mot de passe : ", echo_char="*")
        if password != confirmation:
            print("Erreur : les deux mots de passe ne correspondent pas.")
            continue
        return password


def prompt_optional_field(
    label: str, current: str, validator: Callable[[str], T]
) -> Optional[T]:
    """Demande une saisie facultative : une saisie vide conserve la valeur actuelle.

    Retourne None si l'utilisateur ne saisit rien, sinon la valeur validée.
    """
    while True:
        value = input(f"{label} [{current}] : ")
        if not value.strip():
            return None
        try:
            return validator(value)
        except ValueError as error:
            print(f"Erreur : {error}")