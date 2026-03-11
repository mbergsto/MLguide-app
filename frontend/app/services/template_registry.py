from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from collections.abc import Sequence


@dataclass(frozen=True)
class TemplateSpec:
    family: str
    template_path: str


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
