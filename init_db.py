"""Crée les tables, les départements et le collaborateur temporaire.

Usage : python init_db.py
"""

from sqlalchemy import select

from crm.database import Base, SessionLocal, engine
from crm.models import Department
from crm.permissions import ALL_DEPARTMENTS
from crm.services import ensure_placeholder_employee


def create_tables() -> None:
    """Crée toutes les tables déclarées dans crm/models.py (si elles n'existent pas)."""
    Base.metadata.create_all(engine)


def seed_departments() -> None:
    """Insère les trois départements s'ils ne sont pas déjà présents."""
    with SessionLocal() as session:
        existing = set(session.scalars(select(Department.name)))
        for name in sorted(ALL_DEPARTMENTS):
            if name not in existing:
                session.add(Department(name=name))
        session.commit()


def seed_placeholder_employee() -> None:
    """Crée le collaborateur temporaire s'il n'existe pas encore."""
    with SessionLocal() as session:
        ensure_placeholder_employee(session)
        session.commit()


if __name__ == "__main__":
    create_tables()
    seed_departments()
    seed_placeholder_employee()
    print("Tables, départements et collaborateur temporaire initialisés.")