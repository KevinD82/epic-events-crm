"""Configuration de la connexion à la base de données PostgreSQL."""

import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import DeclarativeBase, sessionmaker

load_dotenv()


def _get_env(name: str) -> str:
    """Retourne une variable d'environnement obligatoire, ou lève une erreur claire."""
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Variable d'environnement manquante : {name} (voir .env.example)")
    return value


def get_database_url() -> URL:
    """Construit l'URL de connexion à partir des variables du fichier .env."""
    return URL.create(
        "postgresql+psycopg",
        username=_get_env("DB_USER"),
        password=_get_env("DB_PASSWORD"),
        host=_get_env("DB_HOST"),
        port=int(_get_env("DB_PORT")),
        database=_get_env("DB_NAME"),
    )


engine = create_engine(get_database_url())
SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    """Classe mère dont hériteront tous les modèles (tables)."""