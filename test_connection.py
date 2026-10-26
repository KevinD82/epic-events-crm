"""Vérifie que l'application se connecte à PostgreSQL avec son compte dédié.

Usage : python test_connection.py
"""

from sqlalchemy import text

from crm.database import engine

if __name__ == "__main__":
    with engine.connect() as conn:
        result = conn.execute(text("SELECT current_user, current_database()"))
        print(result.one())