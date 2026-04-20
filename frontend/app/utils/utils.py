from __future__ import annotations

from typing import Any


def find_selected_row(rows: list[Any], approach_iri: str) -> Any | None:
    return next(
        (
            row
            for row in rows
            if (getattr(row, "approach", None) if not isinstance(row, dict) else row.get("approach"))
            == approach_iri
        ),
        None,
    )


def get_method_label(row: Any | None) -> str | None:
    if row is None:
        return None
    if isinstance(row, dict):
        return row.get("methodLabel")
    return getattr(row, "methodLabel", None)


def build_doi_url(doi: str) -> str:
    return f"https://doi.org/{doi}"
