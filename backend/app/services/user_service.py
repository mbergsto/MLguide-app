# Business logic for users and saved searches.

from __future__ import annotations

from typing import Any

from app.persistence import saved_searches_pg_repository, users_pg_repository


def login_or_create_user(username: str) -> dict[str, Any]:
    return users_pg_repository.login_or_create_user(username)


def save_search(user_id: int, payload: dict[str, Any]) -> dict[str, Any]:
    return saved_searches_pg_repository.save_search(user_id, payload)


def list_saved_searches(user_id: int, limit: int = 20) -> list[dict[str, Any]]:
    return saved_searches_pg_repository.list_saved_searches(user_id, limit)
