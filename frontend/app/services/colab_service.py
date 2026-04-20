# Create Google Colab links for notebooks.

from __future__ import annotations

from integrations import github_notebook_client
from config.config import settings


def create_colab_url(notebook_json: str, method_key: str) -> str:
    return github_notebook_client.upload_notebook_and_get_colab_url(
        notebook_json=notebook_json,
        method_key=method_key or "method",
        token=settings.github_token,
        repo_name=settings.notebooks_repo_name,
        branch=settings.notebooks_repo_branch,
    )
