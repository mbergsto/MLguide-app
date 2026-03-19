# Run queries from queries.yaml
# Include references and abstracts
# Less metadata for efficiency

import os
import sys
import json
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
import yaml
from tqdm import tqdm
from pybliometrics.scopus import ScopusSearch, AbstractRetrieval

from db_services.postgres_db_service import PostgresDBService


# True = do NOT write to DB, only check duplicates and report what would be inserted
# False = check duplicates and insert new rows into DB
DRY_RUN = True


def load_queries(yaml_path: Path):
    # Load YAML queries
    with yaml_path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    return data.get("queries", [])


def ensure_api_key():
    # Load API key
    load_dotenv()
    api_key = os.getenv("SCOPUS_API_KEY")
    if not api_key:
        print("Missing API_KEY in .env", file=sys.stderr)
        sys.exit(1)
    os.environ["PYBLIOMETRICS_API_KEY"] = api_key


def init_pybliometrics():
    # Init client
    import pybliometrics
    api_key = os.environ["PYBLIOMETRICS_API_KEY"]
    pybliometrics.scopus.init(keys=[api_key])


def write_jsonl(records, out_path: Path):
    # Write JSONL
    with out_path.open("w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def fetch_full_for_eid(eid: str, retries: int):
    # Get full metadata for EID and abstracts with retries
    for _ in range(retries):
        try:
            return AbstractRetrieval(eid, id_type="eid", view="FULL")
        except Exception:
            continue
    return None


def normalize_text(value: str | None) -> str:
    return (value or "").strip()


def main():
    script_dir = Path(__file__).resolve().parent
    queries_path = script_dir / "queries.yaml"
    base_out_dir = script_dir / "query-run-output" / datetime.now().strftime("%Y%m%d_%H%M")

    ensure_api_key()
    init_pybliometrics()
    queries = load_queries(queries_path)
    if not queries:
        print("No queries found", file=sys.stderr)
        sys.exit(1)

    retries = int(os.getenv("RETRIES", "3"))
    run_ts = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    summary = []

    # Use all queries, narrow with slicing if testing
    for q in queries:
        qid = q["id"]
        qstr = q["query"]

        q_out_dir = base_out_dir / qid
        q_out_dir.mkdir(parents=True, exist_ok=True)

        out_file = q_out_dir / f"{qid}.jsonl"
        meta_file = q_out_dir / f"{qid}_meta.json"

        try:
            s = ScopusSearch(qstr, view="STANDARD")
            results = s.results or []
            new_records = []
            new_count = 0
            existing_count = 0
            skipped_missing_data_count = 0

            with PostgresDBService() as db_service:
                existing_dois = db_service.existing_article_dois(
                    [getattr(doc, "doi", None) for doc in results]
                )

                for i, doc in enumerate(tqdm(results, desc=f"{qid}")):
                    # Collect minimal metadata
                    eid = getattr(doc, "eid", None)
                    doi = normalize_text(getattr(doc, "doi", None))
                    title = getattr(doc, "title", None)

                    d = {
                        "eid": eid,
                        "doi": doi,
                        "title": title,
                        "query_id": qid,
                        "retrieved_at": run_ts,
                    }

                    if not doi:
                        skipped_missing_data_count += 1
                        print(
                            f"[SKIP-MISSING] {qid} DOI={d.get('doi')} | "
                            f"title={d.get('title')}"
                        )
                        continue

                    if doi in existing_dois:
                        existing_count += 1
                        print(
                            f"[EXISTS] {qid} DOI={doi} | "
                            f"title={d.get('title')}"
                        )
                        continue

                    full_doc = None
                    if eid:
                        # Get both abstract and references in one retrieval call
                        full_doc = fetch_full_for_eid(eid, retries=retries)
                        if full_doc:
                            d["abstract"] = getattr(full_doc, "abstract", None) or getattr(full_doc, "description", None)
                        else:
                            d["abstract"] = None
                    else:
                        d["abstract"] = None

                    if i % 500 == 0 and full_doc:
                        print(f"Quota check ({i} docs): {full_doc.get_key_remaining_quota()} retrievals left")
                        print(f"[{qid}] SEARCH quota resets at: {s.get_key_reset_time()}")

                    norm_abstract = normalize_text(d.get("abstract"))

                    if not norm_abstract:
                        skipped_missing_data_count += 1
                        print(
                            f"[SKIP-MISSING] {qid} DOI={doi} | "
                            f"title={d.get('title')}"
                        )
                        continue

                    if DRY_RUN:
                        print(
                            f"[DRY-RUN] Would insert DOI={doi} | "
                            f"title={d.get('title')}"
                        )
                        inserted = True
                    else:
                        inserted = db_service.insert_article_if_new(
                            doi=doi,
                            abstract_text=norm_abstract,
                        )

                    if inserted:
                        new_records.append(d)
                        new_count += 1
                        existing_dois.add(doi)
                        if DRY_RUN:
                            print(f"[NEW-DRY-RUN] {qid} DOI={doi} | title={d.get('title')}")
                        else:
                            print(f"[NEW] {qid} DOI={doi} | title={d.get('title')}")
                    else:
                        print(
                            f"[SKIP-INSERT] {qid} DOI={doi} | "
                            f"title={d.get('title')}"
                        )

            write_jsonl(new_records, out_file)

            meta = {
                "query_id": qid,
                "query": qstr,
                "n_returned": len(results),
                "new_rows": new_count,
                "existing_rows": existing_count,
                "skipped_missing_data_rows": skipped_missing_data_count,
                "jsonl_rows_written": len(new_records),
                "retrieved_at": run_ts,
                "dry_run": DRY_RUN,
            }
            meta_file.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

            if DRY_RUN:
                print(
                    f"{qid}: {len(results)} results scanned, "
                    f"{new_count} rows would be inserted, "
                    f"{existing_count} already existed, "
                    f"{skipped_missing_data_count} skipped for missing DOI/abstract"
                )
            else:
                print(
                    f"{qid}: {len(results)} results scanned, "
                    f"{new_count} new rows inserted, "
                    f"{existing_count} already existed, "
                    f"{skipped_missing_data_count} skipped for missing DOI/abstract"
                )

            summary.append(meta)

        except Exception as e:
            print(f"{qid}: error: {e}", file=sys.stderr)

    (base_out_dir / "_run_summary.json").write_text(
        json.dumps(
            {
                "run_at": run_ts,
                "dry_run": DRY_RUN,
                "queries": summary,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
