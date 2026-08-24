import os
from pathlib import Path
from sqlalchemy import (
    create_engine,
    MetaData,
    Table,
    Column,
    Integer,
    String,
    Float,
    ForeignKey,
    text,
)
from sqlalchemy.orm import declarative_base

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_SQLITE_PATH = BASE_DIR / "data" / "soy_sin_gluten.db"

# Codificación de la contraseña para evitar errores por caracteres especiales
import urllib.parse
from sqlalchemy import create_engine

password = urllib.parse.quote_plus("Cabezonchi1994")

# Cadena usando el Transaction Pooler (puerto 6543) y tenant ID
DATABASE_URL = f"postgresql+psycopg2://postgres.zvttqxxljkqcedyifgpk:{password}@aws-0-us-west-2.pooler.supabase.com:6543/postgres"

# Instanciación del engine con reconexión activa
engine = create_engine(DATABASE_URL, pool_pre_ping=True)

metadata = MetaData()

# Declarative Base bound to the same MetaData so Base.metadata.create_all works
Base = declarative_base(metadata=metadata)

products = Table(
    "products",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("name", String, nullable=False, unique=True),
    Column("price", Float, nullable=False),
    Column("unit", String, nullable=False),
    Column("active", Integer, nullable=False, default=1),
)

sales = Table(
    "sales",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("product_id", Integer, ForeignKey("products.id"), nullable=False),
    Column("quantity", Float, nullable=False),
    Column("unit_price", Float, nullable=False),
    Column("total", Float, nullable=False),
    Column("sold_at", String, nullable=False),
)


def init_database():
    """Create the application tables if they don't exist."""
    # Create all tables using declarative Base metadata (works with PostgreSQL)
    Base.metadata.create_all(bind=engine)


# Map ORM classes to the existing Table objects so Base.metadata includes them
class Product(Base):
    __table__ = products


class Sale(Base):
    __table__ = sales


class ResultAdapter:
    """Wrap SQLAlchemy Result to expose fetchall/fetchone/lastrowid."""

    def __init__(self, result, cursor=None):
        self._result = result
        self._cursor = cursor

    def fetchall(self):
        return self._result.fetchall()

    def fetchone(self):
        return self._result.fetchone()

    def mappings(self):
        return self._result.mappings()

    @property
    def lastrowid(self):
        # Try inserted_primary_key (works for table inserts);
        try:
            pk = getattr(self._result, "inserted_primary_key", None)
            if pk:
                return pk[0]
        except Exception:
            pass

        try:
            if self._cursor is not None:
                return getattr(self._cursor, "lastrowid", None)
        except Exception:
            pass

        return None


class ConnectionAdapter:
    """Provide a sqlite3-like connection API backed by SQLAlchemy engine.

    - Accepts SQL with `?` placeholders and positional params (tuple/list),
      converting them to named params for SQLAlchemy.
    - Executes write statements in a transaction (commit on success).
    """

    def __init__(self, engine):
        self._engine = engine

    def _convert(self, sql, params):
        sql_text = str(sql) if not isinstance(sql, str) else sql

        if params is None:
            return sql_text, {}

        # Positional parameters (tuple/list): convert `?` to :p0/:p1 ...
        if isinstance(params, (list, tuple)):
            parts = sql_text.split("?")
            if len(parts) - 1 == len(params):
                new_sql = ""
                for i, part in enumerate(parts[:-1]):
                    new_sql += part + f":p{i}"
                new_sql += parts[-1]
                param_dict = {f"p{i}": params[i] for i in range(len(params))}
                return new_sql, param_dict

        # Dict-style params passthrough
        if isinstance(params, dict):
            return sql_text, params

        # Fallback: pass through (may fail for some drivers)
        return sql_text, params

    def execute(self, sql, params=None):
        new_sql, param_obj = self._convert(sql, params)
        sql_text = str(new_sql)

        sql_lower = sql_text.strip().lower()
        write_ops = ("insert", "update", "delete", "create", "drop", "alter")

        if sql_lower.startswith(write_ops):
            with self._engine.begin() as conn:
                if isinstance(param_obj, dict) and param_obj:
                    result = conn.execute(text(sql_text), param_obj)
                else:
                    result = conn.execute(text(sql_text))
                cursor = getattr(result, "cursor", None)
                return ResultAdapter(result, cursor)
        else:
            with self._engine.connect() as conn:
                if isinstance(param_obj, dict) and param_obj:
                    result = conn.execute(text(sql_text), param_obj)
                else:
                    result = conn.execute(text(sql_text))
                cursor = getattr(result, "cursor", None)
                return ResultAdapter(result, cursor)

    def cursor(self):
        return self

    def commit(self):
        # Transactions are committed per statement in this adapter
        return

    def close(self):
        return


def get_connection():
    """Return a connection-like object compatible with the existing codebase."""

    return ConnectionAdapter(engine)
