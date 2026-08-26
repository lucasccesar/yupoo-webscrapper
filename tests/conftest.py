import os
from pathlib import Path

import psycopg
import pytest

SCHEMA_PATH = Path(__file__).parent.parent / "db" / "schema.sql"


@pytest.fixture()
def db_conn():
    conn = psycopg.connect(os.environ["DATABASE_URL"])
    with conn.cursor() as cur:
        cur.execute(SCHEMA_PATH.read_text(encoding="utf-8"))
    conn.commit()

    yield conn

    with conn.cursor() as cur:
        cur.execute("TRUNCATE photos, albums, team_aliases, teams RESTART IDENTITY CASCADE")
    conn.commit()
    conn.close()
