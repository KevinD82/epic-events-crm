"""Crée les tables de la base de données et les départements initiaux.

Usage : python init_db.py
"""

from sqlalchemy import select

from crm.database import Base, SessionLocal, engine
from crm.models import Department

DEPARTMENTS = ("gestion", "commercial", "support")


def create_tables() -> None:
    """Crée toutes les tables déclarées dans crm/models.py (si elles n'existent pas)."""
    Base.metadata.create_all(engine)


def seed_departments() -> None:
    """Insère les trois départements s'ils ne sont pas déjà présents."""
    with SessionLocal() as session:
        existing = set(session.scalars(select(Department.name)))
        for name in DEPARTMENTS:
            if name not in existing:
                session.add(Department(name=name))
        session.commit()


if __name__ == "__main__":
    create_tables()
    seed_departments()
    print("Tables créées et départements initialisés.")