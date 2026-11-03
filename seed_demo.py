"""Remplit la base avec des données de démonstration inspirées du cahier des charges.

Usage : python seed_demo.py
À lancer après init_db.py. Ne fait rien si les données de démonstration existent déjà.
"""

from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from sqlalchemy import select

from create_manager import prompt_password
from crm.database import SessionLocal
from crm.models import Client, Contract, Department, Employee, Event
from crm.permissions import SALES, SUPPORT
from crm.security import hash_password

PARIS = ZoneInfo("Europe/Paris")

DEMO_EMPLOYEES = (
    ("C001", "Bill Boquet", "bill.boquet@epicevents.fr", SALES),
    ("C002", "Lou Bouzin", "lou.bouzin@epicevents.fr", SALES),
    ("S001", "Kate Hastroff", "kate.hastroff@epicevents.fr", SUPPORT),
    ("S002", "Aliénor Vichum", "alienor.vichum@epicevents.fr", SUPPORT),
)


def demo_data_exists(session) -> bool:
    """Indique si les données de démonstration ont déjà été créées."""
    first_email = DEMO_EMPLOYEES[0][2]
    employee = session.scalar(select(Employee).where(Employee.email == first_email))
    return employee is not None


def create_employees(session, password: str) -> dict[str, Employee]:
    """Crée les collaborateurs de démonstration et les retourne par numéro."""
    departments = {d.name: d for d in session.scalars(select(Department))}
    if SALES not in departments or SUPPORT not in departments:
        raise ValueError("Départements introuvables : lancez d'abord init_db.py.")
    employees = {}
    for number, full_name, email, department_name in DEMO_EMPLOYEES:
        employees[number] = Employee(
            employee_number=number,
            full_name=full_name,
            email=email,
            password_hash=hash_password(password),
            department=departments[department_name],
        )
    session.add_all(employees.values())
    return employees


def create_business_data(session, employees: dict[str, Employee]) -> None:
    """Crée les clients, contrats et événements de démonstration."""
    bill, lou, kate = employees["C001"], employees["C002"], employees["S001"]

    kevin_casey = Client(
        full_name="Kevin Casey",
        email="kevin@startup.io",
        phone="+678 123 456 78",
        company_name="Cool Startup LLC",
        sales_contact=bill,
    )
    john_ouick = Client(
        full_name="John Ouick",
        email="john.ouick@parkers.com",
        phone="+33 6 12 34 56 78",
        company_name="Parkers",
        sales_contact=bill,
    )
    alice_martin = Client(
        full_name="Alice Martin",
        email="alice.martin@techlille.fr",
        phone="+33 3 20 12 34 56",
        company_name="Tech Lille SAS",
        sales_contact=lou,
    )

    wedding_contract = Contract(
        client=john_ouick,
        total_amount=Decimal("5000.00"),
        remaining_amount=Decimal("0.00"),
        is_signed=True,
    )
    summit_contract = Contract(
        client=kevin_casey,
        total_amount=Decimal("12000.00"),
        remaining_amount=Decimal("4000.00"),
        is_signed=True,
    )
    unsigned_contract = Contract(
        client=alice_martin,
        total_amount=Decimal("8500.00"),
        remaining_amount=Decimal("8500.00"),
        is_signed=False,
    )

    wedding = Event(
        name="John Ouick Wedding",
        contract=wedding_contract,
        support_contact=kate,
        start_date=datetime(2027, 6, 4, 13, 0, tzinfo=PARIS),
        end_date=datetime(2027, 6, 5, 2, 0, tzinfo=PARIS),
        location="53 Rue du Château, 41120 Candé-sur-Beuvron, France",
        attendees=75,
        notes="Cérémonie à 15 h au bord de la rivière, réception à 17 h. "
        "Kate doit organiser le DJ pour la soirée.",
    )
    summit = Event(
        name="Cool Startup Summit",
        contract=summit_contract,
        support_contact=None,
        start_date=datetime(2027, 9, 15, 9, 0, tzinfo=PARIS),
        end_date=datetime(2027, 9, 15, 18, 0, tzinfo=PARIS),
        location="Grand Palais, Lille",
        attendees=200,
    )

    session.add_all(
        [
            kevin_casey,
            john_ouick,
            alice_martin,
            wedding_contract,
            summit_contract,
            unsigned_contract,
            wedding,
            summit,
        ]
    )


def main() -> None:
    """Crée toutes les données de démonstration en une seule transaction."""
    print("Création des données de démonstration\n")
    with SessionLocal() as session:
        if demo_data_exists(session):
            print("Les données de démonstration existent déjà : rien à faire.")
            return
        print("Choisissez le mot de passe commun aux comptes de démonstration.")
        password = prompt_password()
        try:
            employees = create_employees(session, password)
        except ValueError as error:
            print(f"Erreur : {error}")
            raise SystemExit(1)
        create_business_data(session, employees)
        session.commit()
    print("Données créées : 4 collaborateurs, 3 clients, 3 contrats, 2 événements.")


if __name__ == "__main__":
    main()