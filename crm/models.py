"""Modèles SQLAlchemy : chaque classe correspond à une table de la base."""

from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from crm.database import Base


class Department(Base):
    """Département de l'entreprise : gestion, commercial ou support."""

    __tablename__ = "department"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True)

    employees: Mapped[list["Employee"]] = relationship(back_populates="department")

    def __repr__(self) -> str:
        return f"<Department {self.name}>"


class Employee(Base):
    """Collaborateur d'Epic Events, rattaché à un département."""

    __tablename__ = "employee"

    id: Mapped[int] = mapped_column(primary_key=True)
    employee_number: Mapped[str] = mapped_column(String(20), unique=True)
    full_name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(255), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    must_change_password: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    department_id: Mapped[int] = mapped_column(ForeignKey("department.id"))

    department: Mapped["Department"] = relationship(back_populates="employees")
    clients: Mapped[list["Client"]] = relationship(back_populates="sales_contact")
    supported_events: Mapped[list["Event"]] = relationship(back_populates="support_contact")

    def __repr__(self) -> str:
        return f"<Employee {self.employee_number} {self.full_name}>"


class Client(Base):
    """Client d'Epic Events, suivi par un commercial."""

    __tablename__ = "client"

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(255), unique=True)
    phone: Mapped[str] = mapped_column(String(30))
    company_name: Mapped[str] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    sales_contact_id: Mapped[int] = mapped_column(ForeignKey("employee.id"))

    sales_contact: Mapped["Employee"] = relationship(back_populates="clients")
    contracts: Mapped[list["Contract"]] = relationship(back_populates="client")

    def __repr__(self) -> str:
        return f"<Client {self.full_name} ({self.company_name})>"


class Contract(Base):
    """Contrat passé avec un client pour un événement."""

    __tablename__ = "contract"
    __table_args__ = (
        CheckConstraint("total_amount >= 0", name="ck_contract_total_positive"),
        CheckConstraint("remaining_amount >= 0", name="ck_contract_remaining_positive"),
        CheckConstraint(
            "remaining_amount <= total_amount", name="ck_contract_remaining_le_total"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("client.id"))
    total_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    remaining_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    is_signed: Mapped[bool] = mapped_column(Boolean, default=False)

    client: Mapped["Client"] = relationship(back_populates="contracts")
    event: Mapped[Optional["Event"]] = relationship(back_populates="contract")

    @property
    def sales_contact(self) -> "Employee":
        """Le commercial du contrat est celui du client (pas de doublon en base)."""
        return self.client.sales_contact

    def __repr__(self) -> str:
        return f"<Contract #{self.id} client={self.client_id} signé={self.is_signed}>"


class Event(Base):
    """Événement organisé pour un contrat signé."""

    __tablename__ = "event"
    __table_args__ = (
        CheckConstraint("end_date >= start_date", name="ck_event_dates_order"),
        CheckConstraint("attendees >= 0", name="ck_event_attendees_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(150))
    contract_id: Mapped[int] = mapped_column(ForeignKey("contract.id"), unique=True)
    support_contact_id: Mapped[Optional[int]] = mapped_column(ForeignKey("employee.id"))
    start_date: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    end_date: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    location: Mapped[str] = mapped_column(String(255))
    attendees: Mapped[int]
    notes: Mapped[Optional[str]] = mapped_column(Text)

    contract: Mapped["Contract"] = relationship(back_populates="event")
    support_contact: Mapped[Optional["Employee"]] = relationship(
        back_populates="supported_events"
    )

    @property
    def client(self) -> "Client":
        """Le client de l'événement est celui du contrat (pas de doublon en base)."""
        return self.contract.client

    def __repr__(self) -> str:
        return f"<Event #{self.id} {self.name}>"