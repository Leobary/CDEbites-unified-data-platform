from sqlalchemy import create_engine
from sqlalchemy.engine import URL

from .config import (
    SUPABASE_HOST,
    SUPABASE_PORT,
    SUPABASE_DATABASE,
    SUPABASE_USER,
    SUPABASE_PASSWORD,
)


def get_database_engine():
    """Create a connection engine for the Supabase PostgreSQL database."""
    connection_url = URL.create(
        drivername="postgresql+psycopg",
        username=SUPABASE_USER,
        password=SUPABASE_PASSWORD,
        host=SUPABASE_HOST,
        port=SUPABASE_PORT,
        database=SUPABASE_DATABASE,
        query={"sslmode": "require"},
    )

    engine = create_engine(
        connection_url,
        pool_pre_ping=True,
        pool_size=1,
        max_overflow=0,
        # ensure that the tables are read from a consistent database snapshot during the migration
        isolation_level="REPEATABLE READ",
    )

    return engine
