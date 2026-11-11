"""Fixtures: a real PostgreSQL 17 in a Docker container started by Testcontainers.

The container lives for the whole test session. The scripts from db/ create the tables, the
business logic and the minimal data once. Every test then works in its own transaction that is
always rolled back, so each test starts from exactly the seed data and cannot affect the others.
"""
from pathlib import Path

import psycopg
import pytest
from testcontainers.community.postgres import PostgresContainer

DB_SCRIPTS = Path(__file__).parent.parent / "db"


@pytest.fixture(scope="session")
def database_url():
    with PostgresContainer("postgres:17-alpine", driver=None) as container:
        url = container.get_connection_url()
        with psycopg.connect(url, autocommit=True) as connection:
            for script in sorted(DB_SCRIPTS.glob("*.sql")):
                connection.execute(script.read_text(encoding="utf-8"))
        yield url


@pytest.fixture
def db(database_url):
    with psycopg.connect(database_url) as connection:
        with connection.transaction(force_rollback=True):
            yield connection
