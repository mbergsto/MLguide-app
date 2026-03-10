from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path


@dataclass(frozen=True)
class TemplateSpec:
    family: str
    template_path: str


@lru_cache(maxsize=8)
def _discover_method_templates(template_root: Path) -> dict[str, TemplateSpec]:
    discovered: dict[str, TemplateSpec] = {}
    for file_path in template_root.rglob("*.py.jinja"):
        relative = file_path.relative_to(template_root)
        parts = relative.parts
        if len(parts) < 2:
            continue

        family, filename = parts[0], parts[1]
        method_key = filename.removesuffix(".py.jinja")
        if method_key in {"base"}:
            continue

        discovered[method_key] = TemplateSpec(
            family=family,
            template_path=relative.as_posix(),
        )
    return discovered


def resolve_template(method_key: str, template_root: Path) -> TemplateSpec | None:
    discovered = _discover_method_templates(template_root)
    return discovered.get(method_key)
