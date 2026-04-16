# Postgres

This folder contains SQL updates and upload scripts for PostgreSQL.

The database stores:

- article abstracts
- title embeddings
- abstract embeddings
- users
- saved searches
- activity events
- method feedback

Embeddings use the pgvector extension.

## Main Files

```text
postgres/
+-- upload_abstracts.py              Uploads abstracts from CSV
+-- upload_embeddings.py             Uploads precomputed embeddings
+-- sql/apply_sql_updates.sh         Applies SQL update files
+-- sql/update/                      SQL updates waiting to be applied
+-- sql/done/                        SQL updates already applied
```

## Environment Variables

The upload scripts need:

```text
DATABASE_URL=postgresql://user:password@127.0.0.1:5432/database
```

They read it from the environment or from the root `.env` file.

## SQL Updates

New SQL update files should be placed in:

```text
postgres/sql/update/
```

Apply them with:

```bash
postgres/sql/apply_sql_updates.sh
```

The script runs each `.sql` file inside the PostgreSQL Docker container.

By default it uses:

```text
DB_CONTAINER=mlguide-db
```

You can override it:

```bash
DB_CONTAINER=my-db postgres/sql/apply_sql_updates.sh
```

After an update has been applied and checked, move it to:

```text
postgres/sql/done/
```

## Uploading Abstracts

The abstracts upload script reads a local CSV file. The CSV must contain:

```text
doi
clean_abs
```

Where clean_abs refers to a cleaned abstract.

Run:

```bash
python postgres/upload_abstracts.py
```

You can pass another CSV file:

```bash
python postgres/upload_abstracts.py --csv-path path/to/articles.csv
```

You can also control batch size:

```bash
python postgres/upload_abstracts.py --batch-size 1000
```

## Uploading Embeddings

The embeddings upload script reads local embedding files. Expected files:

```text
title_embeddings.npy
title_embedding_mapping.csv
abstract_embeddings.npy
abstract_embedding_mapping.csv
```

Run:

```bash
python postgres/upload_embeddings.py
```

You can control batch size:

```bash
python postgres/upload_embeddings.py --batch-size 200
```

## Notes

- SQL files in `sql/update/` are pending work.
- SQL files in `sql/done/` have already been applied.
- Keep table creation and schema changes in SQL files when possible.
- The backend also creates some app tables if they do not exist, but SQL files are easier to track.
