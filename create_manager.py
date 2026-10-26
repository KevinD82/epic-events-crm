"""Crée le premier collaborateur du département gestion.

Usage : python create_manager.py
À lancer une seule fois, par l'administrateur, après init_db.py.
"""

from collections.abc import Callable
from getpass import getpass

from sqlalchemy import or_, select

from crm.database import SessionLocal
from crm.models import Department, Employee
from crm.security import hash_password
from crm.validators import validate_email, validate_password, validate_required_text

MANAGEMENT_DEPARTMENT = "gestion"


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


def create_manager(employee_number: str, full_name: str, email: str, password: str) -> None:
    """Enregistre un collaborateur du département gestion.

    Les données doivent déjà être validées.
    Lève ValueError si le département est absent ou si l'employé existe déjà.
    """
    with SessionLocal() as session:
        department = session.scalar(
            select(Department).where(Department.name == MANAGEMENT_DEPARTMENT)
        )
        if department is None:
            raise ValueError("Département « gestion » introuvable : lancez d'abord init_db.py.")

        duplicate = session.scalar(
            select(Employee).where(
                or_(Employee.email == email, Employee.employee_number == employee_number)
            )
        )
        if duplicate is not None:
            raise ValueError("Un collaborateur existe déjà avec cet email ou ce numéro.")

        employee = Employee(
            employee_number=employee_number,
            full_name=full_name,
            email=email,
            password_hash=hash_password(password),
            department=department,
        )
        session.add(employee)
        session.commit()


def main() -> None:
    """Collecte les informations au clavier, puis crée le collaborateur."""
    print("Création d'un collaborateur du département gestion\n")

    employee_number = prompt_field(
        "Numéro d'employé",
        lambda value: validate_required_text(value, "numéro d'employé", 20),
    )
    full_name = prompt_field(
        "Nom complet",
        lambda value: validate_required_text(value, "nom complet", 100),
    )
    email = prompt_field("Email", validate_email)
    password = prompt_password()

    try:
        create_manager(employee_number, full_name, email, password)
    except ValueError as error:
        print(f"Erreur : {error}")
        raise SystemExit(1)

    print(f"Collaborateur {full_name} ({email}) créé dans le département gestion.")


if __name__ == "__main__":
    main()