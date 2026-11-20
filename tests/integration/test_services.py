"""Tests d'intégration des services de lecture (crm/services.py + base de test)."""

from decimal import Decimal

import pytest

from crm.models import Client, Contract, Department, Employee
from crm.permissions import PermissionDeniedError
from crm.services import list_clients, list_contracts, list_employees, list_events

# Un scénario d'intégration par commande de lecture suffit ici :
# les 3 x 3 autorisations sont déjà vérifiées dans test_permissions.py.
@pytest.mark.parametrize(
    "department, service",
    [
        ("gestion", list_clients),
        ("commercial", list_contracts),
        ("support", list_events),
    ],
)
def test_department_can_read(db_session, make_employee, department, service):
    employee = make_employee(department, "E001")
    assert service(db_session, employee) == []


@pytest.mark.parametrize("service", [list_clients, list_contracts, list_events])
def test_department_without_read_permission_is_refused(db_session, service):
    intern = Employee(department=Department(name="stagiaire"))
    with pytest.raises(PermissionDeniedError):
        service(db_session, intern)


def test_list_contracts_returns_the_stored_contracts(db_session, make_employee):
    sales = make_employee("commercial", "C001")
    client = Client(
        full_name="Kevin Casey",
        email="kevin@startup.io",
        phone="+678 123 456 78",
        company_name="Cool Startup LLC",
        sales_contact=sales,
    )
    contract = Contract(
        client=client,
        total_amount=Decimal("1000.00"),
        remaining_amount=Decimal("1000.00"),
        is_signed=False,
    )
    db_session.add_all([client, contract])
    db_session.flush()
    assert list_contracts(db_session, sales) == [contract]


def test_management_can_list_employees(db_session, make_employee):
    manager = make_employee("gestion", "G001")
    make_employee("support", "S001")
    numbers = [employee.employee_number for employee in list_employees(db_session, manager)]
    assert numbers == ["G001", "S001"]


@pytest.mark.parametrize("department", ["commercial", "support"])
def test_other_departments_cannot_list_employees(db_session, make_employee, department):
    employee = make_employee(department, "E001")
    with pytest.raises(PermissionDeniedError):
        list_employees(db_session, employee)