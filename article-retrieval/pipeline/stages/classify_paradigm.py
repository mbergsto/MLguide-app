from __future__ import annotations

import csv
import json
import re
from pathlib import Path

from pipeline.models import BatchPaths, PipelineConfig, StageSummary


def load_keyword_file(path: Path) -> list[str]:
    keywords: list[str] = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            item = line.strip().lower()
            if not item or item.startswith("#"):
                continue
            keywords.append(item)
    return keywords


def load_keywords(base_dir: Path) -> dict[str, list[str]]:
    return {
        "supervised": load_keyword_file(base_dir / "supervised.txt"),
        "unsupervised": load_keyword_file(base_dir / "unsupervised.txt"),
        "reinforcement": load_keyword_file(base_dir / "reinforcement.txt"),
    }


# Explicit paradigm names. If the title or abstract states one (or more) of
# these directly, the article is classified from those names alone (\b
# boundaries keep "supervised" from matching inside "unsupervised").
PARADIGM_NAMES = {
    "supervised": ["supervised learning", "supervised"],
    "unsupervised": ["unsupervised learning", "unsupervised"],
    "reinforcement": ["reinforcement learning", "reinforcement"],
}


def contains_keyword(text: str, keyword: str) -> bool:
    pattern = rf"\b{re.escape(keyword)}\b"
    return re.search(pattern, text) is not None


def resolve_labels(text: str, keywords: dict[str, list[str]]) -> list[str]:
    labels: list[str] = []
    for label, options in keywords.items():
        if any(contains_keyword(text, keyword) for keyword in options):
            labels.append(label)
    return labels or ["unknown"]


def run(config: PipelineConfig, paths: BatchPaths) -> StageSummary:
    keywords_dir = config.article_retrieval_root / "paradigm-keywords"
    keywords = load_keywords(keywords_dir)

    if not paths.methods_csv.exists():
        raise FileNotFoundError(f"Missing input file: {paths.methods_csv}")

    with paths.methods_csv.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    output_rows: list[dict[str, str]] = []
    for row in rows:
        clean_abs = str(row.get("clean_abs", "") or "").lower()
        title = str(row.get("title", "") or "").lower()
        text = f"{title} {clean_abs}"

        # If a paradigm is named directly in the title or abstract, classify from
        # those names — multiple named paradigms yield multiple labels. Otherwise
        # fall back to keyword matching across the title and abstract.
        name_labels = resolve_labels(text, PARADIGM_NAMES)
        if name_labels != ["unknown"]:
            labels = name_labels
        else:
            labels = resolve_labels(text, keywords)

        output_rows.append(
            {
                "doi": row.get("doi", ""),
                "title": row.get("title", ""),
                "clean_abs": row.get("clean_abs", ""),
                "ml_paradigm": json.dumps(labels, ensure_ascii=True),
            }
        )

    with paths.paradigms_csv.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["doi", "title", "clean_abs", "ml_paradigm"],
        )
        writer.writeheader()
        writer.writerows(output_rows)

    return StageSummary(
        name="classify_paradigm",
        message=f"processed={len(output_rows)}",
        data={"processed": len(output_rows)},
    )
