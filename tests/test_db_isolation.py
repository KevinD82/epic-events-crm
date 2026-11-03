"""Vérifie que chaque test dispose d'une base de test vide et isolée."""

from sqlalchemy import func, select

from crm.models import Department


def _count_departments(session):
    return session.scalar(select(func.count()).select_from(Department))


def test_departments_fixture_creates_three_departments(departments, db_session):
    assert _count_departments(db_session) == 3


def test_each_test_starts_with_an_empty_database(db_session):
    assert _count_departments(db_session) == 0