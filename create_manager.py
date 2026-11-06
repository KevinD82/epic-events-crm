"""Crée le premier collaborateur du département gestion.

Usage : python create_manager.py
À lancer une seule fois, par l'administrateur, après init_db.py.
"""

from sqlalchemy import or_, select

from crm.database import SessionLocal
from crm.models import Department, Employee
from crm.permissions import MANAGEMENT
from crm.prompts import prompt_field, prompt_password
from crm.security import hash_password
from crm.validators import validate_email, validate_required_text


def create_manager(employee_number: str, full_name: str, email: str, password: str) -> None:
    """Enregistre un collaborateur du département gestion.

    Les données doivent déjà être validées.
    Lève ValueError si le département est absent ou si l'employé existe déjà.
    """
    with SessionLocal() as session:
        department = session.scalar(
            select(Department).where(Department.name == MANAGEMENT)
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