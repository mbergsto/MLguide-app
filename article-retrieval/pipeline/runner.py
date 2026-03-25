from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from dotenv import load_dotenv

ARTICLE_RETRIEVAL_ROOT = Path(__file__).resolve().parent.parent
PROJECT_ROOT = ARTICLE_RETRIEVAL_ROOT.parent
if str(ARTICLE_RETRIEVAL_ROOT) not in sys.path:
    sys.path.insert(0, str(ARTICLE_RETRIEVAL_ROOT))

from pipeline.models import BatchPaths, PipelineConfig, default_batch_dir


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the article retrieval pipeline.")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run the full pipeline without uploading to Postgres or GraphDB.",
    )
    parser.add_argument(
        "--batch-dir",
        help="Optional batch directory. Defaults to article-retrieval/abstracts/<timestamp>.",
    )
    parser.add_argument(
        "--env-file",
        help="Path to the env file to load. Defaults to <repo>/.env.",
    )
    parser.add_argument(
        "--skip-graphdb",
        action="store_true",
        help="Skip the GraphDB upload stage.",
    )
    parser.add_argument(
        "--graphdb-optional",
        action="store_true",
        help="Continue even if GraphDB upload fails.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    env_path = Path(args.env_file).resolve() if args.env_file else PROJECT_ROOT / ".env"
    load_dotenv(env_path)

    from pipeline.stages import (
        classify_paradigm,
        extract_methods,
        fetch_articles,
        upload_graphdb,
        upload_postgres,
    )

    batch_dir = Path(args.batch_dir).resolve() if args.batch_dir else default_batch_dir(ARTICLE_RETRIEVAL_ROOT)
    config = PipelineConfig(
        article_retrieval_root=ARTICLE_RETRIEVAL_ROOT,
        project_root=PROJECT_ROOT,
        env_path=env_path,
        dry_run=bool(args.dry_run),
        skip_graphdb=bool(args.skip_graphdb),
        graphdb_optional=bool(args.graphdb_optional),
        batch_dir=batch_dir,
    )
    paths = BatchPaths.for_batch_dir(batch_dir)

    stages = [
        fetch_articles.run,
        extract_methods.run,
        classify_paradigm.run,
        upload_postgres.run,
    ]
    if not config.skip_graphdb:
        stages.append(upload_graphdb.run)

    print(f"Batch directory: {paths.batch_dir}")
    print(f"Env file: {config.env_path}")
    print(f"Dry run: {config.dry_run}")
    print(f"Skip GraphDB: {config.skip_graphdb}")

    stage_summaries = []
    for stage in stages:
        result = stage(config, paths)
        stage_summaries.append(result)
        print(f"[{result.name}] {result.message}")

    if not config.dry_run:
        upload_summary_path = paths.batch_dir / "upload_summary.json"
        summary_by_name = {summary.name: summary for summary in stage_summaries}
        postgres_summary = summary_by_name.get("upload_postgres")
        graphdb_summary = summary_by_name.get("upload_graphdb")
        upload_summary = {
            "postgres": postgres_summary.data if postgres_summary and postgres_summary.data else {},
            "graphdb": graphdb_summary.data if graphdb_summary and graphdb_summary.data else {},
            "methods_csv": str(paths.methods_csv),
            "paradigms_csv": str(paths.paradigms_csv),
            "graphdb_ttl": str(paths.graphdb_ttl),
        }
        upload_summary_path.write_text(
            json.dumps(upload_summary, indent=2),
            encoding="utf-8",
        )


if __name__ == "__main__":
    main()
