"""Fixtures communes aux tests qui utilisent la base de données de test."""

import os

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from crm.database import Base, get_database_url
from crm.models import Department
from crm.permissions import MANAGEMENT, SALES, SUPPORT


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