# GraphDB health check query.

from __future__ import annotations

from typing import Any

from app.persistence.graphdb import GraphDBClient


def select_health(db: GraphDBClient) -> dict[str, Any]:
    return db.select("SELECT (1 as ?ok) WHERE {}")
