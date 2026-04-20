# Build method and recommendation context text shown on the method details page.

from __future__ import annotations

from functools import lru_cache

from integrations.api import ApiConfig
from domain.models import RecommendationDetailsResponse
from services import recommendations_service


@lru_cache(maxsize=8)
def load_meta_label_lookup(cfg: ApiConfig) -> dict[str, dict[str, str]]:
    areas, tasks, dataset_types, performance = recommendations_service.fetch_meta_options(cfg)
    return {
        "area": {o.iri: o.label for o in areas},
        "task": {o.iri: o.label for o in tasks},
        "task_family": {o.iri: (o.familyKey or "") for o in tasks},
        "dataset_type": {o.iri: o.label for o in dataset_types},
        "performance": {o.iri: o.label for o in performance},
    }


def _label_or_raw(lookup: dict[str, str], iri: str | None) -> str:
    if not iri:
        return "-"
    return lookup.get(iri, iri)


def _list_labels_or_raw(lookup: dict[str, str], iris: list[str] | None) -> str:
    if not iris:
        return "-"
    return ", ".join(lookup.get(iri, iri) for iri in iris)


def build_request_context_items(
    request_payload: dict,
    lookup: dict[str, dict[str, str]] | None = None,
) -> list[tuple[str, str]]:
    lookup = lookup or {}
    return [
        ("ML area", _label_or_raw(lookup.get("area", {}), request_payload.get("area_iri"))),
        ("Task", _label_or_raw(lookup.get("task", {}), request_payload.get("task_iri"))),
        (
            "Dataset type",
            _label_or_raw(lookup.get("dataset_type", {}), request_payload.get("dataset_type_iri")),
        ),
        (
            "Performance prefs",
            _list_labels_or_raw(lookup.get("performance", {}), request_payload.get("performance_prefs")),
        ),
        ("Problem text", request_payload.get("problem_text") or "-"),
    ]


def build_method_context_items(details: RecommendationDetailsResponse) -> list[tuple[str, str]]:
    description = (details.context.description or "").strip() or "-"
    see_also = (details.context.seeAlso or "").strip()
    see_also_value = f"[{see_also}]({see_also})" if see_also else "-"
    return [
        ("Method Description", description),
        ("See also", see_also_value),
    ]


def normalize_family_key(value: str | None) -> str | None:
    if not value:
        return None
    normalized = value.strip().lower()
    if normalized.endswith("_family"):
        normalized = normalized.removesuffix("_family")
    return normalized or None


def build_request_context(cfg: ApiConfig, request_payload: dict) -> tuple[list[tuple[str, str]], str | None]:
    lookup = load_meta_label_lookup(cfg)
    selected_task_family = normalize_family_key(
        lookup.get("task_family", {}).get(request_payload.get("task_iri") or "")
    )
    return build_request_context_items(request_payload, lookup), selected_task_family
