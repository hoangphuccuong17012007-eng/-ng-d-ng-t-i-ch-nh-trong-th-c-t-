import os
from contextlib import contextmanager
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


@contextmanager
def get_connection(url=None):
    url = url or os.environ.get("DATABASE_URL")

    if not url:
        raise RuntimeError("Chưa đặt biến môi trường DATABASE_URL")

    with psycopg.connect(url, row_factory=dict_row) as conn:
        yield conn


def init_db(url=None):
    schema = SCHEMA_PATH.read_text(encoding="utf-8")

    with get_connection(url) as conn:
        conn.execute(schema)
