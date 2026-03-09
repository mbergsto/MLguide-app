from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import psycopg

from postgres_db_service import load_database_url


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Delete rows from article_abstracts where DOI exists in files under a given folder."
        )
    )
    parser.add_argument(
        "target_folder",
        type=Path,
        help="Folder to scan recursively for JSON/JSONL files that contain DOI values.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Only report matching DOIs in DB; do not delete.",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=1000,
        help="Batch size for DB lookup/deletion (default: 1000).",
    )
    return parser.parse_args()


def normalize_doi(value: str | None) -> str:
    return (value or "").strip()


def collect_dois_from_node(node: Any, output: set[str]) -> None:
    if isinstance(node, dict):
        doi = node.get("doi")
        if isinstance(doi, str):
            norm = normalize_doi(doi)
            if norm:
                output.add(norm)
        for value in node.values():
            collect_dois_from_node(value, output)
        return

    if isinstance(node, list):
        for item in node:
            collect_dois_from_node(item, output)


def extract_dois_from_jsonl(path: Path, output: set[str]) -> None:
    with path.open("r", encoding="utf-8") as f:
        for line_no, raw in enumerate(f, start=1):
            stripped = raw.strip()
            if not stripped:
                continue
            try:
                row = json.loads(stripped)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_no} invalid JSONL: {exc}") from exc
            collect_dois_from_node(row, output)


def extract_dois_from_json(path: Path, output: set[str]) -> None:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"{path} invalid JSON: {exc}") from exc
    collect_dois_from_node(payload, output)


def iter_json_files(folder: Path) -> list[Path]:
    files: list[Path] = []
    for path in folder.rglob("*"):
        if path.is_file() and path.suffix.lower() in {".jsonl", ".json"}:
            files.append(path)
    return sorted(files)


def chunked(items: list[str], size: int):
    for i in range(0, len(items), size):
        yield items[i : i + size]


def fetch_existing_dois(conn: psycopg.Connection, dois: list[str], batch_size: int) -> set[str]:
    existing: set[str] = set()
    with conn.cursor() as cur:
        for batch in chunked(dois, batch_size):
            cur.execute(
                "SELECT doi FROM article_abstracts WHERE doi = ANY(%s)",
                (batch,),
            )
            existing.update(row[0] for row in cur.fetchall())
    return existing


def delete_dois(conn: psycopg.Connection, dois: list[str], batch_size: int) -> int:
    deleted = 0
    with conn.cursor() as cur:
        for batch in chunked(dois, batch_size):
            cur.execute(
                """
                WITH input_dois AS (
                    SELECT unnest(%s::text[]) AS doi
                )
                DELETE FROM article_abstracts aa
                USING input_dois i
                WHERE aa.doi = i.doi
                """,
                (batch,),
            )
            deleted += cur.rowcount
    return deleted


def main() -> None:
    args = parse_args()
    if args.batch_size <= 0:
        raise ValueError("--batch-size must be > 0")

    folder = args.target_folder.resolve()
    if not folder.exists() or not folder.is_dir():
        raise FileNotFoundError(f"Folder not found: {folder}")

    files = iter_json_files(folder)
    if not files:
        print(f"No JSON/JSONL files found in {folder}")
        return

    discovered_dois: set[str] = set()
    for path in files:
        if path.suffix.lower() == ".jsonl":
            extract_dois_from_jsonl(path, discovered_dois)
        else:
            extract_dois_from_json(path, discovered_dois)

    if not discovered_dois:
        print(f"No DOI values found in {len(files)} files under {folder}")
        return

    doi_list = sorted(discovered_dois)
    database_url = load_database_url()

    with psycopg.connect(database_url) as conn:
        existing = fetch_existing_dois(conn, doi_list, args.batch_size)
        existing_list = sorted(existing)

        print(f"Scanned files: {len(files)}")
        print(f"Unique DOIs found in folder: {len(doi_list)}")
        print(f"DOIs currently in article_abstracts: {len(existing_list)}")

        if not existing_list:
            print("Nothing to delete.")
            return

        if args.dry_run:
            print("Dry-run only. No rows deleted.")
            return

        deleted = delete_dois(conn, existing_list, args.batch_size)
        conn.commit()
        print(f"Deleted rows from article_abstracts: {deleted}")


if __name__ == "__main__":
    main()
