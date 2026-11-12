"""Autorisation : vérifie les droits de l'employé connecté selon son département."""

from crm.models import Employee

MANAGEMENT = "gestion"
SALES = "commercial"
SUPPORT = "support"
ALL_DEPARTMENTS = frozenset({MANAGEMENT, SALES, SUPPORT})

PERMISSIONS = {
    # Lecture : tous les collaborateurs
    "read_clients": ALL_DEPARTMENTS,
    "read_contracts": ALL_DEPARTMENTS,
    "read_events": ALL_DEPARTMENTS,
    # Collaborateurs : gestion uniquement
    "read_employees": frozenset({MANAGEMENT}),
    "create_employee": frozenset({MANAGEMENT}),
    "update_employee": frozenset({MANAGEMENT}),
    "delete_employee": frozenset({MANAGEMENT}),
    # Clients : commerciaux (« ses » clients, vérifié à l'étape 6),
    # gestion pour la seule réattribution à un autre commercial
    "create_client": frozenset({SALES}),
    "update_client": frozenset({SALES}),
    "reassign_client": frozenset({MANAGEMENT}),
    # Contrats : gestion (tous), commerciaux (ceux de leurs clients)
    "create_contract": frozenset({MANAGEMENT}),
    "update_contract": frozenset({MANAGEMENT, SALES}),
    # Événements : commerciaux (création), gestion et support (modification)
    "create_event": frozenset({SALES}),
    "update_event": frozenset({MANAGEMENT, SUPPORT}),
}


class PermissionDeniedError(Exception):
    """Levée quand l'employé connecté n'a pas le droit d'effectuer une action."""


def has_permission(employee: Employee, action: str) -> bool:
    """Indique si le département de l'employé l'autorise à effectuer l'action."""
    allowed = PERMISSIONS.get(action, frozenset())
    return employee.department.name in allowed


def require_permission(employee: Employee, action: str) -> None:
    """Lève PermissionDeniedError si l'action est interdite à l'employé."""
    if not has_permission(employee, action):
        raise PermissionDeniedError("Action non autorisée pour votre département.")