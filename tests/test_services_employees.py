"""Tests d'intégration de la gestion des collaborateurs (crm/services.py)."""

import pytest
from sqlalchemy import func, select

from crm.models import Employee
from crm.permissions import PermissionDeniedError
from crm.security import verify_password
from crm.services import (
    NotFoundError,
    check_employee_email_available,
    check_employee_number_available,
    create_employee,
    update_employee,
)
from crm.validators import ValidationError
from tests.conftest import TEST_PASSWORD

NEW_EMPLOYEE = {
    "employee_number": "C010",
    "full_name": "Nouveau Commercial",
    "email": "Nouveau.Commercial@EpicEvents.fr",
    "department_name": "Commercial",
    "password": TEST_PASSWORD,
}


def _count_employees(session):
    return session.scalar(select(func.count()).select_from(Employee))


# --- Création ---


def test_management_can_create_employee(db_session, make_employee):
    manager = make_employee("gestion", "G001")
    employee = create_employee(db_session, manager, **NEW_EMPLOYEE)
    assert employee.id is not None
    assert employee.email == "nouveau.commercial@epicevents.fr"
    assert employee.department.name == "commercial"
    assert verify_password(employee.password_hash, TEST_PASSWORD) is True


@pytest.mark.parametrize("department", ["commercial", "support"])
def test_other_departments_cannot_create_employee(db_session, make_employee, department):
    employee = make_employee(department, "E001")
    with pytest.raises(PermissionDeniedError):
        create_employee(db_session, employee, **NEW_EMPLOYEE)
    assert _count_employees(db_session) == 1


@pytest.mark.parametrize(
    "field, value, message",
    [
        ("email", "nouveau.commercial@epicevents.fr", "email est déjà utilisé"),
        ("employee_number", "C010", "numéro d'employé est déjà utilisé"),
    ],
)
def test_duplicate_email_or_number_is_refused(
    db_session, make_employee, field, value, message
):
    manager = make_employee("gestion", "G001")
    create_employee(db_session, manager, **NEW_EMPLOYEE)
    duplicate = {**NEW_EMPLOYEE, "email": "autre@epicevents.fr", "employee_number": "C011"}
    duplicate[field] = value
    with pytest.raises(ValidationError, match=message):
        create_employee(db_session, manager, **duplicate)


@pytest.mark.parametrize(
    "field, value, message",
    [
        ("email", "pas-un-email", "invalide"),
        ("full_name", "   ", "obligatoire"),
        ("department_name", "stagiaire", "doit valoir"),
        ("password", "court", "au moins 12"),
    ],
)
def test_invalid_data_is_refused(db_session, make_employee, field, value, message):
    manager = make_employee("gestion", "G001")
    with pytest.raises(ValidationError, match=message):
        create_employee(db_session, manager, **{**NEW_EMPLOYEE, field: value})
    assert _count_employees(db_session) == 1


def test_department_missing_from_database_is_refused(
    db_session, make_employee, departments
):
    manager = make_employee("gestion", "G001")
    db_session.delete(departments["support"])
    db_session.flush()
    data = {**NEW_EMPLOYEE, "department_name": "support"}
    with pytest.raises(ValidationError, match="introuvable"):
        create_employee(db_session, manager, **data)


# --- Disponibilité de l'email et du numéro ---


@pytest.mark.parametrize(
    "check, value",
    [
        (check_employee_email_available, "S001@EpicEvents.fr"),
        (check_employee_number_available, "S001"),
    ],
)
def test_own_value_is_not_a_duplicate(db_session, make_employee, check, value):
    employee = make_employee("support", "S001")
    check(db_session, value, exclude_id=employee.id)


@pytest.mark.parametrize(
    "check, value",
    [
        (check_employee_email_available, "s001@epicevents.fr"),
        (check_employee_number_available, "S001"),
    ],
)
def test_value_of_another_employee_is_refused(db_session, make_employee, check, value):
    make_employee("support", "S001")
    other = make_employee("support", "S002")
    with pytest.raises(ValidationError, match="déjà utilisé"):
        check(db_session, value, exclude_id=other.id)


# --- Modification ---


def test_management_can_update_another_employee(db_session, make_employee):
    manager = make_employee("gestion", "G001")
    target = make_employee("support", "S001")
    updated, _, _ = update_employee(
        db_session,
        manager,
        target.id,
        full_name="Kate Hastroff",
        department_name="Commercial",
    )
    assert updated.full_name == "Kate Hastroff"
    assert updated.department.name == "commercial"
    assert updated.email == "s001@epicevents.fr"


def test_fields_not_provided_are_unchanged(db_session, make_employee):
    manager = make_employee("gestion", "G001")
    target = make_employee("support", "S001")
    update_employee(db_session, manager, target.id)
    assert target.employee_number == "S001"
    assert target.department.name == "support"


def test_unknown_employee_is_not_found(db_session, make_employee):
    manager = make_employee("gestion", "G001")
    with pytest.raises(NotFoundError, match="introuvable"):
        update_employee(db_session, manager, 999999, full_name="Personne")


@pytest.mark.parametrize("department", ["commercial", "support"])
def test_other_departments_cannot_update(db_session, make_employee, department):
    employee = make_employee(department, "E001")
    target = make_employee("support", "S001")
    with pytest.raises(PermissionDeniedError):
        update_employee(db_session, employee, target.id, full_name="Pirate")


def test_manager_cannot_change_own_department(db_session, make_employee):
    manager = make_employee("gestion", "G001")
    with pytest.raises(PermissionDeniedError, match="propre département"):
        update_employee(db_session, manager, manager.id, department_name="support")
    assert manager.department.name == "gestion"


def test_manager_can_update_own_name(db_session, make_employee):
    manager = make_employee("gestion", "G001")
    update_employee(
        db_session, manager, manager.id, full_name="Kevin", department_name="gestion"
    )
    assert manager.full_name == "Kevin"


def test_invalid_field_leaves_employee_unchanged(db_session, make_employee):
    manager = make_employee("gestion", "G001")
    target = make_employee("support", "S001")
    make_employee("support", "S002")
    with pytest.raises(ValidationError, match="déjà utilisé"):
        update_employee(
            db_session,
            manager,
            target.id,
            full_name="Nouveau Nom",
            email="s002@epicevents.fr",
        )
    assert target.full_name == "Employé S001"


def test_management_can_update_employee_number(db_session, make_employee):
    manager = make_employee("gestion", "G001")
    target = make_employee("support", "S001")
    update_employee(db_session, manager, target.id, employee_number=" S100 ")
    assert target.employee_number == "S100"