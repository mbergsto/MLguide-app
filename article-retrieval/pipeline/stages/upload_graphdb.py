from __future__ import annotations

import csv

from db_services.graphd_service import GraphDBConnectionError, GraphDBService, normalize_text
from pipeline.models import BatchPaths, PipelineConfig, StageSummary


def load_rows_by_doi(csv_path, required_columns: set[str]) -> dict[str, dict[str, str]]:
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)

        if not reader.fieldnames or not required_columns.issubset(set(reader.fieldnames)):
            raise ValueError(
                f"CSV must contain columns {sorted(required_columns)}. "
                f"Found: {reader.fieldnames}"
            )

        rows_by_doi: dict[str, dict[str, str]] = {}
        for row in reader:
            doi = normalize_text(row.get("doi"))
            if not doi:
                continue
            rows_by_doi[doi] = row

    return rows_by_doi


def merge_rows(
    methods_rows: dict[str, dict[str, str]],
    paradigm_rows: dict[str, dict[str, str]],
) -> list[dict[str, str]]:
    merged: list[dict[str, str]] = []
    for doi, method_row in methods_rows.items():
        row = dict(method_row)
        row["ml_paradigm"] = paradigm_rows.get(doi, {}).get("ml_paradigm", "")
        merged.append(row)
    return merged


def run(config: PipelineConfig, paths: BatchPaths) -> StageSummary:
    if not paths.methods_csv.exists():
        raise FileNotFoundError(f"Missing input file: {paths.methods_csv}")
    if not paths.paradigms_csv.exists():
        raise FileNotFoundError(f"Missing input file: {paths.paradigms_csv}")

    methods_rows = load_rows_by_doi(
        paths.methods_csv,
        required_columns={"doi", "title", "ml_methods_regex"},
    )
    paradigm_rows = load_rows_by_doi(
        paths.paradigms_csv,
        required_columns={"doi", "ml_paradigm"},
    )
    merged_rows = merge_rows(methods_rows, paradigm_rows)

    with GraphDBService() as db_service:
        ttl = db_service.build_turtle(merged_rows)
        paths.graphdb_ttl.write_text(ttl, encoding="utf-8")

        if config.dry_run:
            return StageSummary(
                name="upload_graphdb",
                message=f"prepared={len(merged_rows)}, upload_skipped=True",
                data={
                    "prepared": len(merged_rows),
                    "upload_skipped": True,
                },
            )

        try:
            response = db_service.upload_turtle(ttl)
        except GraphDBConnectionError as exc:
            if not config.graphdb_optional:
                raise
            return StageSummary(
                name="upload_graphdb",
                message=f"prepared={len(merged_rows)}, upload_skipped=True, reason={exc}",
                data={
                    "prepared": len(merged_rows),
                    "upload_skipped": True,
                    "reason": str(exc),
                },
            )

        return StageSummary(
            name="upload_graphdb",
            message=f"prepared={len(merged_rows)}, status={response.status_code}",
            data={
                "prepared": len(merged_rows),
                "status": response.status_code,
            },
        )
