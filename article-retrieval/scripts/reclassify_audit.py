# Audit GraphDB for articles affected by the only change since classify_paradigm
# last ran: direct paradigm-name matching on the title and abstract.
#
# For each article we check that single case -- does the title or abstract name a
# paradigm directly? If so, that name match becomes the new classification and we
# flag it when it differs from the stored ml_area. If no paradigm name is present
# the article is left untouched: the keyword-fallback path is unchanged from when
# classify_paradigm ran, so it cannot produce a new classification.
#
# READ-ONLY: this script never writes to GraphDB or Postgres. It only reads the
# current ml_area triples, reclassifies from the dataset CSV (title + abstract),
# compares, and writes a report CSV of the differences.
#
# Usage:
#   cd article-retrieval
#   python scripts/reclassify_audit.py
#   python scripts/reclassify_audit.py --csv ../data/ml_articles_dataset.csv --out reclassify_changes.csv

from __future__ import annotations

import argparse
import csv
import os
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv

ARTICLE_RETRIEVAL_ROOT = Path(__file__).resolve().parent.parent
PROJECT_ROOT = ARTICLE_RETRIEVAL_ROOT.parent
if str(ARTICLE_RETRIEVAL_ROOT) not in sys.path:
    sys.path.insert(0, str(ARTICLE_RETRIEVAL_ROOT))

# Single source of truth for the classification logic and the label<->IRI map.
from db_services.graphd_service import AREA_MAP, normalize_text
from pipeline.stages.classify_paradigm import PARADIGM_NAMES, resolve_labels

# Strip the angle brackets AREA_MAP stores for Turtle and build both directions.
LABEL_TO_IRI = {label: value.strip("<>") for label, value in AREA_MAP.items()}
IRI_TO_LABEL = {iri: label for label, iri in LABEL_TO_IRI.items()}


def name_match_labels(title: str, abstract: str) -> set[str] | None:
    """Labels from a direct paradigm-name match in the title or abstract.

    Returns None when no paradigm name is present, signalling "leave untouched":
    the keyword-fallback path is unchanged since classify_paradigm ran, so it
    cannot yield a new classification for these articles.
    """
    labels = resolve_labels(f"{title} {abstract}".lower(), PARADIGM_NAMES)
    if labels == ["unknown"]:
        return None
    return set(labels)


def graphdb_query_url() -> str:
    base_url = os.getenv("GRAPHDB_BASE_URL")
    repo_id = os.getenv("GRAPHDB_REPO_ID")
    if not base_url or not repo_id:
        raise SystemExit("GRAPHDB_BASE_URL or GRAPHDB_REPO_ID not set (check .env)")
    return f"{base_url.rstrip('/')}/repositories/{repo_id}"


def graphdb_auth() -> tuple[str, str] | None:
    user = os.getenv("GRAPHDB_USERNAME")
    password = os.getenv("GRAPHDB_PASSWORD")
    return (user, password) if user and password else None


def fetch_current_areas(query_url: str, auth: tuple[str, str] | None) -> dict[str, set[str]]:
    """doi -> set of currently-stored paradigm labels (empty set = no ml_area)."""
    sparql = f"""
    PREFIX mla: <http://example.com/ml-articles/>
    SELECT ?doi ?area WHERE {{
      ?article a mla:Article ;
               <https://schema.org/doi> ?doi .
      OPTIONAL {{ ?article mla:ml_area ?area }}
    }}
    """
    response = requests.post(
        query_url,
        data={"query": sparql},
        headers={"Accept": "application/sparql-results+json"},
        auth=auth,
        timeout=float(os.getenv("GRAPHDB_TIMEOUT_SECONDS", "300")),
    )
    response.raise_for_status()

    current: dict[str, set[str]] = {}
    for binding in response.json()["results"]["bindings"]:
        doi = normalize_text(binding["doi"]["value"])
        if not doi:
            continue
        areas = current.setdefault(doi, set())
        area_iri = binding.get("area", {}).get("value")
        if area_iri:
            # Map known IRIs back to labels; keep raw IRI if unexpected.
            areas.add(IRI_TO_LABEL.get(area_iri, area_iri))
    return current


def load_csv(csv_path: Path) -> dict[str, dict[str, str]]:
    """doi -> {title, clean_abs} from the dataset CSV."""
    by_doi: dict[str, dict[str, str]] = {}
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            doi = normalize_text(row.get("doi"))
            if doi:
                by_doi[doi] = row
    return by_doi


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", default=str(PROJECT_ROOT / "data" / "ml_articles_dataset.csv"))
    parser.add_argument("--out", default=str(ARTICLE_RETRIEVAL_ROOT / "reclassify_changes.csv"))
    parser.add_argument("--env-file", default=str(PROJECT_ROOT / ".env"))
    args = parser.parse_args()

    load_dotenv(args.env_file)

    csv_path = Path(args.csv)
    if not csv_path.exists():
        raise SystemExit(f"Dataset CSV not found: {csv_path}")

    csv_by_doi = load_csv(csv_path)
    current_by_doi = fetch_current_areas(graphdb_query_url(), graphdb_auth())

    changed: list[dict[str, str]] = []
    missing_text = 0
    name_matched = 0
    for doi, old_labels in current_by_doi.items():
        source = csv_by_doi.get(doi)
        if source is None:
            # No title/abstract available to re-examine this DB article.
            missing_text += 1
            continue

        new_labels = name_match_labels(
            normalize_text(source.get("title")),
            normalize_text(source.get("clean_abs")),
        )
        if new_labels is None:
            # No paradigm name present -> unchanged since classify_paradigm ran.
            continue

        name_matched += 1
        if new_labels != old_labels:
            changed.append(
                {
                    "doi": doi,
                    "title": normalize_text(source.get("title")),
                    "old_areas": ";".join(sorted(old_labels)) or "(none)",
                    "new_areas": ";".join(sorted(new_labels)) or "(none)",
                    "added": ";".join(sorted(new_labels - old_labels)),
                    "removed": ";".join(sorted(old_labels - new_labels)),
                }
            )

    out_path = Path(args.out)
    with out_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=["doi", "title", "old_areas", "new_areas", "added", "removed"]
        )
        writer.writeheader()
        writer.writerows(changed)

    total = len(current_by_doi)
    print(f"Articles in GraphDB:           {total}")
    print(f"Skipped (no text in CSV):      {missing_text}")
    print(f"Paradigm named in text:        {name_matched}")
    print(f"Classification changed:        {len(changed)}")
    print(f"Report written to:             {out_path}")


if __name__ == "__main__":
    main()
