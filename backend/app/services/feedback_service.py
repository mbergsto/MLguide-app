from __future__ import annotations

from typing import Any

import psycopg

from app.persistence.postgres import get_postgres_connection
from app.core.settings import settings


def _ensure_users_table(conn: psycopg.Connection) -> None:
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


def _ensure_method_feedback_table(conn: psycopg.Connection) -> None:
    _ensure_users_table(conn)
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


def get_smoothed_feedback_score_map(approach_iris: list[str]) -> dict[str, float]:
    approach_iris = [iri for iri in dict.fromkeys(approach_iris) if iri]
    if not approach_iris:
        return {}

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

    prior_strength = max(float(settings.ranking_feedback_prior_strength), 0.0)
    prior_mean = float(settings.ranking_feedback_prior_mean)
    neutral_rating = float(settings.ranking_feedback_neutral_rating)
    max_distance = max(5.0 - neutral_rating, neutral_rating - 1.0, 1.0)

    scores: dict[str, float] = {}
    for row in rows:
        approach_iri = str(row.get("approach_iri") or "")
        rating_count = int(row.get("rating_count") or 0)
        average_rating = float(row.get("average_rating") or neutral_rating)
        smoothed_rating = (
            (prior_strength * prior_mean) + (rating_count * average_rating)
        ) / (prior_strength + rating_count)
        normalized_score = (smoothed_rating - neutral_rating) / max_distance
        scores[approach_iri] = max(min(float(normalized_score), 1.0), -1.0)

    return scores


def apply_feedback_boost(
    recommendation_rows: list[dict[str, Any]],
    feedback_score_map: dict[str, float],
) -> list[dict[str, Any]]:
    feedback_weight = max(float(settings.ranking_feedback_weight), 0.0)
    if not recommendation_rows or not feedback_score_map or feedback_weight <= 0.0:
        return recommendation_rows

    indexed = list(enumerate(recommendation_rows))

    def sort_key(item: tuple[int, dict[str, Any]]) -> tuple[float, int]:
        idx, row = item
        approach = str(row.get("approach") or "").strip()
        feedback_score = float(feedback_score_map.get(approach, 0.0))
        base_rank_score = 1.0 / (idx + 1.0)
        combined_score = base_rank_score + (feedback_weight * feedback_score)
        return (-combined_score, idx)

    return [row for _, row in sorted(indexed, key=sort_key)]
