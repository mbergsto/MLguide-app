from __future__ import annotations

import csv

from db_services.postgres_db_service import PostgresDBService
from pipeline.models import BatchPaths, PipelineConfig, StageSummary


def run(config: PipelineConfig, paths: BatchPaths) -> StageSummary:
    if not paths.methods_csv.exists():
        raise FileNotFoundError(f"Missing input file: {paths.methods_csv}")

    inserted = 0
    existing = 0
    skipped = 0

    with paths.methods_csv.open("r", encoding="utf-8", newline="") as f, PostgresDBService() as db_service:
        reader = csv.DictReader(f)
        for row in reader:
            doi = str(row.get("doi", "") or "").strip()
            clean_abs = str(row.get("clean_abs", "") or "").strip()

            if not doi or not clean_abs:
                skipped += 1
                continue

            if db_service.article_exists(doi):
                existing += 1
                continue

            if config.dry_run:
                inserted += 1
                continue

            if db_service.insert_article_if_new(doi=doi, abstract_text=clean_abs):
                inserted += 1
            else:
                existing += 1

    mode = "would_insert" if config.dry_run else "inserted"
    return StageSummary(
        name="upload_postgres",
        message=f"{mode}={inserted}, existing={existing}, skipped={skipped}",
        data={
            mode: inserted,
            "existing": existing,
            "skipped": skipped,
        },
    )
