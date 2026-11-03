"""Accès aux données : requêtes de lecture sur la base (couche Repository)."""

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from crm.models import Client, Contract, Event


def get_all_clients(session: Session) -> list[Client]:
    """Retourne tous les clients, triés par nom, avec leur commercial."""
    query = (
        select(Client)
        .options(selectinload(Client.sales_contact))
        .order_by(Client.full_name, Client.id)
    )
    return list(session.scalars(query))


def get_all_contracts(session: Session) -> list[Contract]:
    """Retourne tous les contrats, du plus ancien au plus récent, avec leur client."""
    query = (
        select(Contract)
        .options(selectinload(Contract.client).selectinload(Client.sales_contact))
        .order_by(Contract.id)
    )
    return list(session.scalars(query))


def get_all_events(session: Session) -> list[Event]:
    """Retourne tous les événements, par date de début, avec contrat et support."""
    query = (
        select(Event)
        .options(
            selectinload(Event.contract).selectinload(Contract.client),
            selectinload(Event.support_contact),
        )
        .order_by(Event.start_date, Event.id)
    )
    return list(session.scalars(query))