
"""Création et vérification des jetons JWT (authentification persistante)."""

import hashlib
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt
from dotenv import load_dotenv
from sqlalchemy import select
from sqlalchemy.orm import Session

from crm.models import Employee
from crm.security import hash_password, verify_password

load_dotenv()

ALGORITHM = "HS256"
DEFAULT_EXPIRATION_MINUTES = 120
TOKEN_FILE = Path.home() / ".epicevents" / "token"
INVALID_CREDENTIALS = "Email ou mot de passe incorrect."

_DUMMY_PASSWORD_HASH = hash_password(
    "mot-de-passe-factice-pour-egaliser-le-temps"
)


class AuthenticationError(Exception):
    """Levée quand l'utilisateur n'est pas, ou plus, authentifié."""


def _get_secret_key() -> str:
    """Retourne la clé de signature définie dans le fichier .env."""
    secret = os.getenv("JWT_SECRET_KEY")
    if not secret:
        raise RuntimeError(
            "Variable d'environnement manquante : JWT_SECRET_KEY (voir .env.example)"
        )
    return secret


def _get_expiration() -> timedelta:
    """Retourne la durée de validité d'un jeton JWT."""
    minutes = os.getenv(
        "JWT_EXPIRATION_MINUTES",
        DEFAULT_EXPIRATION_MINUTES,
    )
    return timedelta(minutes=float(minutes))


def create_access_token(employee_id: int, password_hash: str) -> str:
    """Crée un jeton lié au mot de passe actuel du collaborateur."""
    now = datetime.now(timezone.utc)

    payload = {
        "sub": str(employee_id),
        "pwd": hashlib.sha256(
            password_hash.encode("utf-8")
        ).hexdigest(),
        "iat": now,
        "exp": now + _get_expiration(),
    }

    return jwt.encode(
        payload,
        _get_secret_key(),
        algorithm=ALGORITHM,
    )


def decode_access_token(token: str) -> int:
    """Vérifie un jeton JWT et retourne l'identifiant de l'employé."""
    try:
        payload = jwt.decode(
            token,
            _get_secret_key(),
            algorithms=[ALGORITHM],
            options={"require": ["exp", "sub"]},
        )

    except jwt.ExpiredSignatureError as error:
        raise AuthenticationError(
            "Session expirée : reconnectez-vous avec la commande login."
        ) from error

    except jwt.InvalidTokenError as error:
        raise AuthenticationError(
            "Jeton invalide : reconnectez-vous avec la commande login."
        ) from error

    return int(payload["sub"])


def save_token(token: str) -> None:
    """Enregistre le jeton sur l'ordinateur de l'utilisateur."""
    TOKEN_FILE.parent.mkdir(mode=0o700, exist_ok=True)
    TOKEN_FILE.write_text(token, encoding="utf-8")
    TOKEN_FILE.chmod(0o600)


def load_token() -> str:
    """Lit le jeton enregistré."""
    try:
        return TOKEN_FILE.read_text(encoding="utf-8").strip()

    except FileNotFoundError as error:
        raise AuthenticationError(
            "Vous n'êtes pas connecté : utilisez la commande login."
        ) from error


def delete_token() -> None:
    """Supprime le jeton enregistré."""
    TOKEN_FILE.unlink(missing_ok=True)


def get_current_employee(session: Session) -> Employee:
    """Retrouve le collaborateur connecté à partir de son jeton."""
    employee_id = decode_access_token(load_token())
    employee = session.get(Employee, employee_id)

    if employee is None:
        delete_token()
        raise AuthenticationError(
            "Vous n'êtes pas connecté : utilisez la commande login."
        )

    # Un changement de mot de passe invalide les anciens jetons.
    payload = jwt.decode(
        load_token(),
        _get_secret_key(),
        algorithms=[ALGORITHM],
    )

    expected = hashlib.sha256(
        employee.password_hash.encode("utf-8")
    ).hexdigest()

    if payload.get("pwd") != expected:
        delete_token()
        raise AuthenticationError(
            "Session invalidée : reconnectez-vous avec login."
        )

    return employee


def authenticate(session: Session, email: str, password: str) -> Employee:
    """Vérifie l'adresse e-mail et le mot de passe."""
    email = email.strip().lower()

    employee = session.scalar(
        select(Employee).where(Employee.email == email)
    )

    if employee is None:
        verify_password(_DUMMY_PASSWORD_HASH, password)
        raise AuthenticationError(INVALID_CREDENTIALS)

    if not verify_password(employee.password_hash, password):
        raise AuthenticationError(INVALID_CREDENTIALS)

    return employee


def require_authentication(
    session: Session,
    *,
    allow_password_change: bool = False,
) -> Employee:
    """Contrôle la connexion et renouvelle le jeton après une action autorisée."""
    employee = get_current_employee(session)

    if employee.must_change_password and not allow_password_change:
        raise AuthenticationError(
            "Mot de passe temporaire : lancez change-password "
            "avant toute autre commande."
        )

    # Renouvelle la session à chaque commande authentifiée.
    save_token(
        create_access_token(
            employee.id,
            employee.password_hash,
        )
    )

    return employee
