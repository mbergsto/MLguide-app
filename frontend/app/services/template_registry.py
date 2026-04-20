# Find the notebook template file for a method.


from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from collections.abc import Sequence


ML_ONTOLOGY_PREFIX = "http://h-da.de/ml-ontology/"


@dataclass(frozen=True)
class MethodCatalogEntry:
    iri: str
    preflabel: str


@dataclass(frozen=True)
class TemplateSpec:
    family: str
    template_path: str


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


@lru_cache(maxsize=8)
def _discover_method_templates(template_root: Path) -> dict[str, list[TemplateSpec]]:
    discovered: dict[str, list[TemplateSpec]] = {}
    for file_path in template_root.rglob("*.py.jinja"):
        relative = file_path.relative_to(template_root)
        parts = relative.parts
        if len(parts) < 2:
            continue

        family, filename = parts[0], parts[1]
        method_key = filename.removesuffix(".py.jinja")
        if method_key in {"base", "default"}:
            continue

        discovered.setdefault(method_key, []).append(
            TemplateSpec(
            family=family,
            template_path=relative.as_posix(),
        )
        )
    for method_key, candidates in discovered.items():
        discovered[method_key] = sorted(candidates, key=lambda spec: spec.template_path)
    return discovered


def resolve_template(
    method_key: str,
    template_root: Path,
    preferred_families: Sequence[str] | None = None,
) -> TemplateSpec | None:
    discovered = _discover_method_templates(template_root)
    candidates = discovered.get(method_key, [])
    if not candidates:
        return None

    if not preferred_families:
        return candidates[0]

    family_priority = {family: i for i, family in enumerate(preferred_families) if family}
    default_priority = len(family_priority)
    ranked = sorted(
        candidates,
        key=lambda spec: (family_priority.get(spec.family, default_priority), spec.template_path),
    )
    return ranked[0]
