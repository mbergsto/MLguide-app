# Postgres queries for users.

from __future__ import annotations

from typing import Any

import psycopg

from app.persistence.postgres import get_postgres_connection


def ensure_users_table(conn: psycopg.Connection) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                username VARCHAR(64) UNIQUE NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
            """
        )
    conn.commit()


def user_exists(conn: psycopg.Connection, user_id: int) -> bool:
    with conn.cursor() as cur:
        cur.execute("SELECT 1 FROM users WHERE id = %s", (user_id,))
        return cur.fetchone() is not None


def login_or_create_user(username: str) -> dict[str, Any]:
    with get_postgres_connection() as conn:
        ensure_users_table(conn)
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO users (username)
                VALUES (%s)
                ON CONFLICT (username)
                DO UPDATE SET username = EXCLUDED.username
                RETURNING id, username, created_at
                """,
                (username,),
            )
            row = cur.fetchone()
        conn.commit()

    if not isinstance(row, dict):
        raise RuntimeError("Failed to load user")
    return row
