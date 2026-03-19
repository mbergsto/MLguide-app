from __future__ import annotations

import csv
from functools import lru_cache

from sentence_transformers import SentenceTransformer

from db_services.postgres_db_service import PostgresDBService, load_embedding_model_name
from pipeline.models import BatchPaths, PipelineConfig, StageSummary


@lru_cache(maxsize=1)
def get_embedding_model() -> SentenceTransformer:
    return SentenceTransformer(load_embedding_model_name())


def run(config: PipelineConfig, paths: BatchPaths) -> StageSummary:
    if not paths.methods_csv.exists():
        raise FileNotFoundError(f"Missing input file: {paths.methods_csv}")

    inserted = 0
    existing = 0
    skipped = 0
    title_embeddings_upserted = 0
    abstract_embeddings_upserted = 0

    with paths.methods_csv.open("r", encoding="utf-8", newline="") as f, PostgresDBService() as db_service:
        reader = csv.DictReader(f)
        rows_to_upload: list[dict[str, str]] = []
        for row in reader:
            doi = str(row.get("doi", "") or "").strip()
            clean_abs = str(row.get("clean_abs", "") or "").strip()
            title = str(row.get("title", "") or "").strip()

            if not doi or not clean_abs:
                skipped += 1
                continue

            if db_service.article_exists(doi):
                existing += 1
                continue

            if config.dry_run:
                inserted += 1
                continue

            rows_to_upload.append(
                {
                    "doi": doi,
                    "title": title,
                    "clean_abs": clean_abs,
                }
            )

        if not config.dry_run and rows_to_upload:
            model = get_embedding_model()
            title_vectors = model.encode(
                [row["title"] for row in rows_to_upload],
                convert_to_numpy=True,
                normalize_embeddings=False,
            )
            abstract_vectors = model.encode(
                [row["clean_abs"] for row in rows_to_upload],
                convert_to_numpy=True,
                normalize_embeddings=False,
            )

            for index, row in enumerate(rows_to_upload):
                doi = row["doi"]
                clean_abs = row["clean_abs"]
                title_vector = title_vectors[index].tolist()
                abstract_vector = abstract_vectors[index].tolist()

                if db_service.insert_article_if_new(doi=doi, abstract_text=clean_abs):
                    inserted += 1
                else:
                    existing += 1
                    continue

                db_service.upsert_title_embedding(doi=doi, embedding=title_vector)
                db_service.upsert_abstract_embedding(doi=doi, embedding=abstract_vector)
                title_embeddings_upserted += 1
                abstract_embeddings_upserted += 1

        elif not config.dry_run:
            inserted = 0

    mode = "would_insert" if config.dry_run else "inserted"
    return StageSummary(
        name="upload_postgres",
        message=(
            f"{mode}={inserted}, existing={existing}, skipped={skipped}, "
            f"title_embeddings={title_embeddings_upserted}, "
            f"abstract_embeddings={abstract_embeddings_upserted}"
        ),
        data={
            mode: inserted,
            "existing": existing,
            "skipped": skipped,
            "title_embeddings_upserted": title_embeddings_upserted,
            "abstract_embeddings_upserted": abstract_embeddings_upserted,
            "embedding_model_name": load_embedding_model_name(),
        },
    )
