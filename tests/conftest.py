"""Fixtures communes aux tests qui utilisent la base de données de test."""

import os

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from crm import auth
from crm.database import Base, get_database_url
from crm.models import Department, Employee
from crm.permissions import MANAGEMENT, SALES, SUPPORT
from crm.security import hash_password

TEST_PASSWORD = "EpicEvents2026!"


@pytest.fixture(scope="session")
def test_engine():
    """Moteur relié à la base de test : crée les tables, puis les supprime."""
    database = os.getenv("TEST_DB_NAME", "epicevents_test")
    if database == os.getenv("DB_NAME"):
        raise RuntimeError("TEST_DB_NAME doit être différent de DB_NAME.")
    engine = create_engine(get_database_url().set(database=database))
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def db_session(test_engine):
    """Session de test : toutes ses modifications sont annulées à la fin du test."""
    connection = test_engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    yield session
    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture
def departments(db_session):
    """Les trois départements, enregistrés dans la base de test."""
    created = {name: Department(name=name) for name in (MANAGEMENT, SALES, SUPPORT)}
    db_session.add_all(created.values())
    db_session.flush()
    return created


@pytest.fixture
def make_employee(db_session, departments):
    """Fabrique d'employés enregistrés dans la base de test."""

    def _make(department_name, employee_number):
        employee = Employee(
            employee_number=employee_number,
            full_name=f"Employé {employee_number}",
            email=f"{employee_number.lower()}@epicevents.fr",
            password_hash=hash_password(TEST_PASSWORD),
            department=departments[department_name],
        )
        db_session.add(employee)
        db_session.flush()
        return employee

    return _make


@pytest.fixture
def token_file(tmp_path, monkeypatch):
    """Redirige le fichier de jeton vers un dossier temporaire."""
    path = tmp_path / ".epicevents" / "token"
    monkeypatch.setattr(auth, "TOKEN_FILE", path)
    return path