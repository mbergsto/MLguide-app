# Postgres queries for method feedback.

from __future__ import annotations

from typing import Any

import psycopg

from app.persistence.postgres import get_postgres_connection
from app.persistence.users_pg_repository import ensure_users_table


def _ensure_method_feedback_table(conn: psycopg.Connection) -> None:
    ensure_users_table(conn)
    with conn.cursor() as cur:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS method_feedback (
                id BIGSERIAL PRIMARY KEY,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                session_id UUID NOT NULL,
                user_id INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
                approach_iri TEXT NOT NULL,
                rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
                problem_text TEXT NULL,
                area_iri TEXT NULL,
                task_iri TEXT NULL,
                dataset_type_iri TEXT NULL
            )
            """
        )
        cur.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_method_feedback_approach_iri
            ON method_feedback (approach_iri)
            """
        )
        cur.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_method_feedback_created_at
            ON method_feedback (created_at DESC)
            """
        )
    conn.commit()


def create_method_feedback(payload: dict[str, Any]) -> dict[str, Any]:
    with get_postgres_connection() as conn:
        _ensure_method_feedback_table(conn)
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO method_feedback (
                    session_id,
                    user_id,
                    approach_iri,
                    rating,
                    problem_text,
                    area_iri,
                    task_iri,
                    dataset_type_iri
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING
                    id,
                    created_at,
                    session_id,
                    user_id,
                    approach_iri,
                    rating,
                    problem_text,
                    area_iri,
                    task_iri,
                    dataset_type_iri
                """,
                (
                    payload["session_id"],
                    payload.get("user_id"),
                    payload["approach_iri"],
                    payload["rating"],
                    payload.get("problem_text"),
                    payload.get("area_iri"),
                    payload.get("task_iri"),
                    payload.get("dataset_type_iri"),
                ),
            )
            row = cur.fetchone()
        conn.commit()

    if not isinstance(row, dict):
        raise RuntimeError("Failed to create method feedback")
    return row


def get_feedback_rating_rows(approach_iris: list[str]) -> list[dict[str, Any]]:
    with get_postgres_connection() as conn:
        _ensure_method_feedback_table(conn)
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    approach_iri,
                    COUNT(*)::INTEGER AS rating_count,
                    AVG(rating)::FLOAT AS average_rating
                FROM method_feedback
                WHERE approach_iri = ANY(%s::text[])
                GROUP BY approach_iri
                """,
                (approach_iris,),
            )
            rows = cur.fetchall() or []

    return [row for row in rows if isinstance(row, dict)]
