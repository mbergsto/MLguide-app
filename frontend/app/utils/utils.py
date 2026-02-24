from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any


ML_ONTOLOGY_PREFIX = "http://h-da.de/ml-ontology/"


@dataclass(frozen=True)
class MethodCatalogEntry:
    iri: str
    preflabel: str


@lru_cache(maxsize=4)
def load_method_catalog(catalog_path: Path) -> dict[str, MethodCatalogEntry]:
    entries: dict[str, MethodCatalogEntry] = {}
    for line in catalog_path.read_text(encoding="utf-8").splitlines():
        raw = line.strip()
        if not raw or raw.startswith("#"):
            continue
        iri, sep, preflabel = raw.partition(",")
        if not sep:
            continue
        iri = iri.strip()
        preflabel = preflabel.strip()
        if not iri:
            continue
        entries[iri] = MethodCatalogEntry(iri=iri, preflabel=preflabel)
    return entries


def iri_to_method_key(iri: str | None) -> str:
    if not iri:
        return ""
    trimmed = iri.strip().rstrip("/")
    if not trimmed:
        return ""
    if trimmed.startswith(ML_ONTOLOGY_PREFIX):
        return trimmed.removeprefix(ML_ONTOLOGY_PREFIX)
    return trimmed.rsplit("/", maxsplit=1)[-1]


def resolve_template_method(
    approach_iri: str | None,
    method_label: str | None,
    catalog_path: Path,
) -> tuple[str, MethodCatalogEntry | None, bool]:
    method_key = iri_to_method_key(approach_iri)
    if not approach_iri:
        return method_key, None, False

    try:
        catalog = load_method_catalog(catalog_path)
    except OSError:
        return method_key, None, False

    entry = catalog.get(approach_iri)
    if entry is None:
        return method_key, None, False

    label_matches = bool(method_label) and method_label.strip().casefold() == entry.preflabel.casefold()
    return method_key, entry, label_matches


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
