from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


@dataclass
class PipelineConfig:
    article_retrieval_root: Path
    project_root: Path
    env_path: Path
    dry_run: bool
    skip_graphdb: bool
    graphdb_optional: bool
    batch_dir: Path


@dataclass
class BatchPaths:
    batch_dir: Path
    abstracts_dataset_csv: Path
    methods_csv: Path
    paradigms_csv: Path
    graphdb_ttl: Path

    @classmethod
    def for_batch_dir(cls, batch_dir: Path) -> "BatchPaths":
        return cls(
            batch_dir=batch_dir,
            abstracts_dataset_csv=batch_dir / "abstracts_dataset.csv",
            methods_csv=batch_dir / "abstracts_with_ml_methods.csv",
            paradigms_csv=batch_dir / "abstracts_with_ml_paradigm.csv",
            graphdb_ttl=batch_dir / "out.ttl",
        )


@dataclass
class StageSummary:
    name: str
    message: str
    data: dict[str, int | str | bool] | None = None


def default_batch_dir(article_retrieval_root: Path) -> Path:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M")
    return article_retrieval_root / "abstracts" / timestamp
