from __future__ import annotations

import csv
import json
import os
from pathlib import Path

from dotenv import load_dotenv
import yaml
from pybliometrics.scopus import AbstractRetrieval, ScopusSearch

from db_services.postgres_db_service import PostgresDBService
from pipeline.models import BatchPaths, PipelineConfig, StageSummary

MAX_SCANNED_RESULTS = 44500


def load_queries(queries_path: Path) -> list[dict]:
    with queries_path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    return data.get("queries", [])


def init_scopus(env_path: Path) -> None:
    load_dotenv(env_path)
    api_key = os.getenv("SCOPUS_API_KEY", "").strip()
    if not api_key:
        raise ValueError("SCOPUS_API_KEY is missing in .env")

    os.environ["PYBLIOMETRICS_API_KEY"] = api_key

    import pybliometrics

    pybliometrics.scopus.init(keys=[api_key])


def clean_abstract_text(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, list):
        return " ".join(str(item).strip() for item in value if str(item).strip())
    return str(value).strip()


def fetch_full_abstract(eid: str, retries: int = 3) -> str:
    for _ in range(retries):
        try:
            full_doc = AbstractRetrieval(eid, id_type="eid", view="FULL")
            return clean_abstract_text(
                getattr(full_doc, "abstract", None) or getattr(full_doc, "description", None)
            )
        except Exception:
            continue
    return ""


def run(config: PipelineConfig, paths: BatchPaths) -> StageSummary:
    init_scopus(config.env_path)
    queries = load_queries(config.article_retrieval_root / "queries.yaml")
    if not queries:
        raise ValueError("No queries found in article-retrieval/queries.yaml")

    paths.batch_dir.mkdir(parents=True, exist_ok=True)

    seen_dois: set[str] = set()
    records: list[dict[str, str]] = []
    scanned_results = 0
    skipped_missing = 0
    skipped_existing = 0
    skipped_previously_skipped = 0
    progress_interval = 500

    with PostgresDBService() as db_service:
        for query in queries:
            if scanned_results >= MAX_SCANNED_RESULTS:
                break

            query_id = str(query.get("id", "")).strip()
            query_text = str(query.get("query", "")).strip()
            if not query_id or not query_text:
                continue

            search = ScopusSearch(query_text, view="STANDARD")
            query_results = search.results or []
            print(f"[fetch_articles] query={query_id} results={len(query_results)}")
            for doc in query_results:
                if scanned_results >= MAX_SCANNED_RESULTS:
                    break

                scanned_results += 1

                if scanned_results % progress_interval == 0:
                    print(
                        f"[fetch_articles] progress scanned={scanned_results}, "
                        f"new={len(records)}, skipped_existing={skipped_existing}, "
                        f"skipped_missing={skipped_missing}, "
                        f"skipped_previously_skipped={skipped_previously_skipped}"
                    )

                doi = str(getattr(doc, "doi", "") or "").strip()
                eid = str(getattr(doc, "eid", "") or "").strip()
                title = str(getattr(doc, "title", "") or "").strip()

                if not doi or not eid:
                    skipped_missing += 1
                    continue
                if doi in seen_dois:
                    continue
                if db_service.article_exists(doi):
                    skipped_existing += 1
                    continue
                if db_service.skipped_article_exists(doi):
                    skipped_previously_skipped += 1
                    continue

                abstract = fetch_full_abstract(eid)
                if not abstract:
                    skipped_missing += 1
                    continue

                seen_dois.add(doi)
                records.append(
                    {
                        "query_id": query_id,
                        "eid": eid,
                        "doi": doi,
                        "title": title,
                        "abstract": abstract,
                    }
                )

    with paths.abstracts_dataset_csv.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["query_id", "eid", "doi", "title", "abstract"],
        )
        writer.writeheader()
        writer.writerows(records)

    summary_path = paths.batch_dir / "fetch_article_summary.json"
    summary_path.write_text(
        json.dumps(
            {
                "scanned_results": scanned_results,
                "new_articles_found": len(records),
                "skipped_missing": skipped_missing,
                "skipped_existing": skipped_existing,
                "skipped_previously_skipped": skipped_previously_skipped,
                "dry_run": config.dry_run,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    return StageSummary(
        name="fetch_articles",
        message=(
            f"scanned={scanned_results}, "
            f"new={len(records)}, "
            f"skipped_existing={skipped_existing}, "
            f"skipped_missing={skipped_missing}, "
            f"skipped_previously_skipped={skipped_previously_skipped}"
        ),
        data={
            "scanned_results": scanned_results,
            "new_articles_found": len(records),
            "skipped_existing": skipped_existing,
            "skipped_missing": skipped_missing,
            "skipped_previously_skipped": skipped_previously_skipped,
        },
    )
