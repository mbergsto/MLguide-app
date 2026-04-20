# Business logic for method feedback and feedback-based ranking.

from __future__ import annotations

from typing import Any

from app.core.settings import settings
from app.persistence import feedback_pg_repository


def create_method_feedback(payload: dict[str, Any]) -> dict[str, Any]:
    return feedback_pg_repository.create_method_feedback(payload)


def get_smoothed_feedback_score_map(approach_iris: list[str]) -> dict[str, float]:
    approach_iris = [iri for iri in dict.fromkeys(approach_iris) if iri]
    if not approach_iris:
        return {}

    rows = feedback_pg_repository.get_feedback_rating_rows(approach_iris)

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
