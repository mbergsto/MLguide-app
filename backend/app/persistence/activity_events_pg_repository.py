# Postgres queries for activity events.

from __future__ import annotations

from typing import Any

import psycopg

from app.persistence.postgres import get_postgres_connection


def _ensure_activity_events_table(conn: psycopg.Connection) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS app_activity_events (
                id BIGSERIAL PRIMARY KEY,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                session_id UUID NOT NULL,
                event_type VARCHAR(64) NOT NULL,
                event_name VARCHAR(128) NOT NULL
            )
            """
        )
        cur.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_app_activity_events_created_at
            ON app_activity_events (created_at DESC)
            """
        )
        cur.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_app_activity_events_session_id
            ON app_activity_events (session_id)
            """
        )
    conn.commit()


def create_event(payload: dict[str, Any]) -> dict[str, Any]:
    with get_postgres_connection() as conn:
        _ensure_activity_events_table(conn)
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO app_activity_events (session_id, event_type, event_name)
                VALUES (%s, %s, %s)
                RETURNING id, created_at, session_id, event_type, event_name
                """,
                (
                    payload["session_id"],
                    payload["event_type"],
                    payload["event_name"],
                ),
            )
            row = cur.fetchone()
        conn.commit()

    if not isinstance(row, dict):
        raise RuntimeError("Failed to create activity event")
    return row
