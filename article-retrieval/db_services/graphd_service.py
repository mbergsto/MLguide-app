from __future__ import annotations

import ast
import os
import re
from pathlib import Path
from typing import Iterable
from urllib.parse import urlparse

import requests

BASE = "http://example.com/ml-articles/"
ML = "http://h-da.de/ml-ontology/"

AREA_MAP = {
    "supervised": f"<{ML}supervised_learning>",
    "unsupervised": f"<{ML}unsupervised_learning>",
    "reinforcement": f"<{ML}reinforcement_learning>",
}

ROOT = Path(__file__).resolve().parent.parent.parent
ENV_FILES = [
    ROOT / ".env",
]


def normalize_text(value: str | None) -> str:
    return (value or "").strip()


def sanitize(text: str) -> str:
    text = str(text).replace("/", "_")
    text = re.sub(r"[^A-Za-z0-9_]", "_", text)
    return text


def escape_literal(text: str) -> str:
    return str(text).replace("\\", "\\\\").replace('"', '\\"')


def parse_list_cell(cell: object) -> list[str]:
    if cell is None:
        return []
    if isinstance(cell, list):
        return [normalize_text(str(item)) for item in cell if normalize_text(str(item))]

    raw = normalize_text(str(cell))
    if not raw:
        return []

    try:
        parsed = ast.literal_eval(raw)
    except Exception:
        return []

    if not isinstance(parsed, list):
        return []

    return [normalize_text(str(item)) for item in parsed if normalize_text(str(item))]


def load_graphdb_update_url() -> str:
    base_url = os.getenv("GRAPHDB_BASE_URL")
    repo_id = os.getenv("GRAPHDB_REPO_ID")

    if not base_url or not repo_id:
        for env_file in ENV_FILES:
            if not env_file.exists():
                continue
            for raw in env_file.read_text(encoding="utf-8").splitlines():
                line = raw.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, env_value = line.split("=", 1)
                clean_value = env_value.strip().strip('"').strip("'")
                if key.strip() == "GRAPHDB_BASE_URL" and not base_url:
                    base_url = clean_value
                elif key.strip() == "GRAPHDB_REPO_ID" and not repo_id:
                    repo_id = clean_value

    if not base_url or not repo_id:
        raise ValueError("GRAPHDB_BASE_URL or GRAPHDB_REPO_ID not found in environment or .env")

    base_url = base_url.rstrip("/")
    return f"{base_url}/repositories/{repo_id}/statements"


def load_graphdb_timeout_seconds() -> float:
    raw_value = normalize_text(os.getenv("GRAPHDB_TIMEOUT_SECONDS"))
    if not raw_value:
        return 120.0
    try:
        return float(raw_value)
    except ValueError:
        return 120.0


class GraphDBConnectionError(RuntimeError):
    pass


class GraphDBService:
    def __init__(self, graphdb_update_url: str | None = None) -> None:
        self._graphdb_update_url = graphdb_update_url
        self._timeout_seconds = load_graphdb_timeout_seconds()
        self._session: requests.Session | None = None

    def __enter__(self) -> "GraphDBService":
        self._session = requests.Session()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if self._session is None:
            return
        self._session.close()
        self._session = None

    def build_turtle(
        self,
        article_rows: Iterable[dict[str, object]],
    ) -> str:
        triples: list[str] = []

        for row in article_rows:
            doi = normalize_text(row.get("doi"))  # type: ignore[arg-type]
            title = normalize_text(row.get("title"))  # type: ignore[arg-type]
            methods = parse_list_cell(row.get("ml_methods_regex"))
            paradigms = parse_list_cell(row.get("ml_paradigm"))

            if not doi:
                continue

            article_uri = BASE + "doi_" + sanitize(doi)
            title_escaped = escape_literal(title)
            doi_escaped = escape_literal(doi)

            article_block = [
                f"<{article_uri}>",
                f"  a <{BASE}Article> ;",
                f'  <https://schema.org/doi> "{doi_escaped}" ;',
                f'  <http://purl.org/dc/terms/title> "{title_escaped}" ;',
            ]
            article_block[-1] = article_block[-1].rstrip(" ;") + " ."
            triples.append("\n".join(article_block))

            for method in methods:
                method_uri = BASE + "Method_" + sanitize(method)
                triples.append(f"<{article_uri}> <{BASE}mentionsMethod> <{method_uri}> .")
                triples.append(
                    f"<{method_uri}> a <{BASE}Method> ; "
                    f'<http://www.w3.org/2000/01/rdf-schema#label> "{escape_literal(method)}" .'
                )

            for paradigm in paradigms:
                ml_area = AREA_MAP.get(paradigm.lower())
                if not ml_area:
                    continue
                triples.append(f"<{article_uri}> <{BASE}ml_area> {ml_area} .")

        return (
            f"@prefix mla: <{BASE}> .\n"
            f"@prefix ml: <{ML}> .\n\n"
            + "\n\n".join(triples)
            + "\n"
        )

    def upload_turtle(self, ttl: str) -> requests.Response:
        if self._session is None:
            raise RuntimeError("GraphDBService must be used as a context manager")

        update_url = self._graphdb_update_url or load_graphdb_update_url()

        try:
            response = self._session.post(
                update_url,
                data=ttl.encode("utf-8"),
                headers={"Content-Type": "text/turtle"},
                timeout=self._timeout_seconds,
            )
            response.raise_for_status()
            return response
        except requests.RequestException as exc:
            parsed = urlparse(update_url)
            host = parsed.hostname or "<unknown>"
            hint = ""
            if isinstance(exc, requests.ReadTimeout):
                hint = (
                    f" GraphDB did not finish ingesting the Turtle payload before the "
                    f"{self._timeout_seconds:g}s timeout. Increase GRAPHDB_TIMEOUT_SECONDS "
                    f"or retry with --graphdb-optional if you want the pipeline to continue."
                )
            elif host == "graphdb":
                hint = " The hostname 'graphdb' only works from the Docker network. Use http://127.0.0.1:7200 when running on the host."
            elif host in {"127.0.0.1", "localhost"}:
                hint = " The hostname points to the local host. If this code runs inside a container, use http://graphdb:7200 instead."
            raise GraphDBConnectionError(
                f"Failed to upload Turtle to GraphDB at {update_url}.{hint}"
            ) from exc
