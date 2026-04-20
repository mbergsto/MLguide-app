# Business logic for activity events.

from __future__ import annotations

from typing import Any

from app.persistence import activity_events_pg_repository


def create_event(payload: dict[str, Any]) -> dict[str, Any]:
    return activity_events_pg_repository.create_event(payload)
