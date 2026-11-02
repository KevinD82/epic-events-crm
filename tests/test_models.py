"""Tests unitaires des modèles (crm/models.py), sans base de données."""

from crm.models import Client, Contract, Department, Employee, Event


def _employee():
    """Employé de test créé en mémoire, jamais enregistré en base."""
    return Employee(
        employee_number="G001",
        full_name="DELCROIX Kevin",
        email="kevin@epicevents.fr",
        password_hash="$argon2id$hash-de-test",
    )


def test_department_repr():
    assert repr(Department(name="gestion")) == "<Department gestion>"


def test_employee_repr_never_shows_password_hash():
    employee = _employee()
    assert repr(employee) == "<Employee G001 DELCROIX Kevin>"
    assert "argon2" not in repr(employee)


def test_client_repr():
    client = Client(full_name="Kevin Casey", company_name="Cool Startup LLC")
    assert repr(client) == "<Client Kevin Casey (Cool Startup LLC)>"


def test_contract_sales_contact_comes_from_client():
    commercial = _employee()
    contract = Contract(client=Client(sales_contact=commercial))
    assert contract.sales_contact is commercial


def test_contract_repr():
    contract = Contract(id=7, client_id=3, is_signed=False)
    assert repr(contract) == "<Contract #7 client=3 signé=False>"


def test_event_client_comes_from_contract():
    client = Client(full_name="Kevin Casey")
    event = Event(contract=Contract(client=client))
    assert event.client is client


def test_event_repr():
    event = Event(id=5, name="John Ouick Wedding")
    assert repr(event) == "<Event #5 John Ouick Wedding>"