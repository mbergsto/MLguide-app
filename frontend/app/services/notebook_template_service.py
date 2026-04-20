# Prepare notebook templates for methods.

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, TemplateNotFound

from config.config import settings
from services.notebook_builder_service import build_notebook_json
from services.template_registry import resolve_template, resolve_template_method


TEMPLATE_ROOT = Path(__file__).resolve().parents[2] / "templates" / "notebooks"
METHOD_CATALOG_PATH = Path(__file__).resolve().parents[2] / "templates" / "methods.txt"


@dataclass(frozen=True)
class NotebookTemplateResult:
    template_method: str
    rendered_code: str | None
    notebook_json: str | None
    has_colab_cfg: bool


def prepare_notebook_template(
    *,
    approach_iri: str,
    method_label: str | None,
    method_title: str,
    request_payload: dict,
    selected_task_family: str | None = None,
) -> NotebookTemplateResult:
    template_method, _, _ = resolve_template_method(
        approach_iri=approach_iri,
        method_label=method_label,
        catalog_path=METHOD_CATALOG_PATH,
    )

    preferred_families = [selected_task_family] if selected_task_family else None
    template_spec = resolve_template(
        template_method,
        TEMPLATE_ROOT,
        preferred_families=preferred_families,
    )
    has_colab_cfg = bool(settings.github_token and settings.notebooks_repo_name)

    if template_spec is None:
        return NotebookTemplateResult(
            template_method=template_method,
            rendered_code=None,
            notebook_json=None,
            has_colab_cfg=has_colab_cfg,
        )

    env = Environment(
        loader=FileSystemLoader(str(TEMPLATE_ROOT)),
        autoescape=False,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    try:
        template = env.get_template(template_spec.template_path)
    except TemplateNotFound:
        return NotebookTemplateResult(
            template_method=template_method,
            rendered_code=None,
            notebook_json=None,
            has_colab_cfg=has_colab_cfg,
        )

    rendered_code = template.render(
        method_key=template_method,
        method_title=method_title,
        problem_text=request_payload.get("problem_text"),
        target_column="target",
        family=template_spec.family,
    )
    notebook_json = build_notebook_json(method_title, rendered_code)
    return NotebookTemplateResult(
        template_method=template_method,
        rendered_code=rendered_code,
        notebook_json=notebook_json,
        has_colab_cfg=has_colab_cfg,
    )
