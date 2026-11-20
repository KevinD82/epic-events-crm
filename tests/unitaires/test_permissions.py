"""Tests unitaires de l'autorisation (crm/permissions.py), sans base de données."""

import pytest

from crm.models import Department, Employee
from crm.permissions import (
    PERMISSIONS,
    PermissionDeniedError,
    has_permission,
    require_permission,
)

# Matrice du cahier des charges, réécrite indépendamment du code testé.
EXPECTED = {
    "read_clients": {"gestion", "commercial", "support"},
    "read_contracts": {"gestion", "commercial", "support"},
    "read_events": {"gestion", "commercial", "support"},
    "read_employees": {"gestion"},
    "create_employee": {"gestion"},
    "update_employee": {"gestion"},
    "delete_employee": {"gestion"},
    "reset_password": {"gestion"},
    "create_client": {"commercial"},
    "update_client": {"commercial"},
    "reassign_client": {"gestion"},
    "create_contract": {"gestion"},
    "update_contract": {"gestion", "commercial"},
    "create_event": {"commercial"},
    "assign_support": {"gestion"},
    "update_event": {"support"},
}
DEPARTMENTS = ("gestion", "commercial", "support")


def _employee(department_name):
    """Employé de test du département demandé, créé en mémoire."""
    return Employee(department=Department(name=department_name))


def test_every_action_is_documented():
    assert set(PERMISSIONS) == set(EXPECTED)


@pytest.mark.parametrize(
    "department, action",
    [(department, action) for action in EXPECTED for department in DEPARTMENTS],
)
def test_permission_matrix(department, action):
    expected = department in EXPECTED[action]
    assert has_permission(_employee(department), action) is expected


@pytest.mark.parametrize("department", DEPARTMENTS)
def test_unknown_action_is_denied(department):
    assert has_permission(_employee(department), "drop_database") is False


def test_require_permission_allows_authorized_employee():
    require_permission(_employee("gestion"), "create_employee")


def test_require_permission_blocks_unauthorized_employee():
    with pytest.raises(PermissionDeniedError, match="non autorisée"):
        require_permission(_employee("support"), "create_employee")


