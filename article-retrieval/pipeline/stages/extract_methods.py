from __future__ import annotations

import csv
import json
import re
import unicodedata

from db_services.postgres_db_service import PostgresDBService
from pipeline.models import BatchPaths, PipelineConfig, StageSummary


def clean_text(text: object) -> str:
    if not isinstance(text, str):
        return ""

    text = unicodedata.normalize("NFKC", text).strip()
    text = re.sub(r"https?://\S+|www\.\S+", " ", text, flags=re.IGNORECASE)

    lead_patterns = [
        r"^\s*©\s*\d{4}\s*",
        r"^\s*copyright\s*©?\s*\d{0,4}\s*",
        r"^\s*(the\s+author(?:s)?|by\s+the\s+author(?:s)?|author(?:s)?\s+licensee)\b.*?(?=\.\s|$)",
        r"^\s*published\s+by\b.*?(?=\.\s|$)",
        r"^\s*all\s+rights\s+reserved\b.*?(?=\.\s|$)",
        r"^\s*under\s+exclusive\s+licen[cs]e\s+to\b.*?(?=\.\s|$)",
        r"^\s*(elsevier|springer|wiley|ieee|asme|informa|scitepress)\b.*?(?=\.\s|$)",
    ]

    changed = True
    while changed:
        changed = False
        for pattern in lead_patterns:
            updated = re.sub(pattern, " ", text, flags=re.IGNORECASE)
            if updated != text:
                text = updated.strip()
                changed = True

    text = re.sub(r"\b(i\.?\s*e\.?|e\.?\s*g\.?|etc\.?)\b", " ", text, flags=re.IGNORECASE)
    text = text.lower()
    text = re.sub(r"[-‐‑–—]", " ", text)
    text = re.sub(r"\b(?:19|20)\d{2}\b", " ", text)
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def extract_methods(text: str, term_dict: dict[str, list[str]]) -> list[str]:
    found: list[str] = []

    for method, phrases in term_dict.items():
        for phrase in phrases:
            pattern = r"\b" + re.escape(phrase.lower()) + r"\b"
            if re.search(pattern, text):
                found.append(method)
                break

    return suppress_generic_neural_network(list(dict.fromkeys(found)))


def suppress_generic_neural_network(methods: list[str]) -> list[str]:
    has_specific_neural_network = any(
        "neural network" in method.casefold() and method.casefold() != "neural network"
        for method in methods
    )
    if not has_specific_neural_network:
        return methods

    return [method for method in methods if method.casefold() != "neural network"]


def run(config: PipelineConfig, paths: BatchPaths) -> StageSummary:
    methods_dict_path = config.article_retrieval_root / "ml_methods" / "ml_methods_dict.json"
    if not paths.abstracts_dataset_csv.exists():
        raise FileNotFoundError(f"Missing input file: {paths.abstracts_dataset_csv}")

    with methods_dict_path.open("r", encoding="utf-8") as f:
        methods_dict = json.load(f)

    with paths.abstracts_dataset_csv.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    output_rows: list[dict[str, str]] = []
    dropped_without_methods = 0
    skipped_articles_written = 0
    with PostgresDBService() as db_service:
        for row in rows:
            abstract = row.get("abstract", "")
            clean_abs = clean_text(abstract)
            methods = extract_methods(clean_abs, methods_dict)
            if not methods:
                dropped_without_methods += 1
                if not config.dry_run:
                    inserted = db_service.insert_skipped_article_if_new(
                        doi=row.get("doi", ""),
                        query_id=row.get("query_id", ""),
                        reason="no_ml_methods",
                    )
                    if inserted:
                        skipped_articles_written += 1
                continue

            output_rows.append(
                {
                    "query_id": row.get("query_id", ""),
                    "eid": row.get("eid", ""),
                    "doi": row.get("doi", ""),
                    "title": row.get("title", ""),
                    "abstract": abstract,
                    "clean_abs": clean_abs,
                    "ml_methods_regex": json.dumps(methods, ensure_ascii=True),
                }
            )

    with paths.methods_csv.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "query_id",
                "eid",
                "doi",
                "title",
                "abstract",
                "clean_abs",
                "ml_methods_regex",
            ],
        )
        writer.writeheader()
        writer.writerows(output_rows)

    return StageSummary(
        name="extract_methods",
        message=f"kept={len(output_rows)}, dropped_without_methods={dropped_without_methods}",
        data={
            "kept": len(output_rows),
            "dropped_without_methods": dropped_without_methods,
            "skipped_articles_written": skipped_articles_written,
        },
    )
