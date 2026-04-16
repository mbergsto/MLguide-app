# Article Retrieval

This folder contains the pipeline for finding articles and preparing them for MLguide.

The pipeline can:

- read Scopus queries from `queries.yaml`
- fetch article metadata and abstracts
- skip articles that are already in PostgreSQL
- extract ML method names from abstracts
- classify each article by ML paradigm
- upload article abstracts and embeddings to PostgreSQL
- upload article-method links to GraphDB

## Main Files

```text
article-retrieval/
+-- queries.yaml                     Scopus queries
+-- requirements.txt                 Python dependencies
+-- pipeline/runner.py               Main pipeline entry point
+-- pipeline/stages/                 Individual pipeline stages
+-- db_services/                     GraphDB and PostgreSQL helpers
+-- ml_methods/ml_methods_dict.json  Method dictionary
+-- paradigm-keywords/               Keyword lists for paradigm classification
+-- abstracts/                       Batch outputs
+-- scripts/                         Older scripts and notebooks
```

## Setup

From the repository root:

```bash
cd article-retrieval
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

The pipeline expects a `.env` file in the repository root.

Required values:

```text
SCOPUS_API_KEY=
DATABASE_URL=
GRAPHDB_BASE_URL=
GRAPHDB_REPO_ID=
EMBEDDING_MODEL_NAME=sentence-transformers/all-mpnet-base-v2
```

## Running the Pipeline

From the `article-retrieval` folder:

```bash
python -m pipeline.runner
```

This creates a new batch folder:

```text
article-retrieval/abstracts/YYYYMMDD_HHMM/
```

Common options:

```bash
python -m pipeline.runner --dry-run
python -m pipeline.runner --skip-graphdb
python -m pipeline.runner --graphdb-optional
python -m pipeline.runner --batch-dir abstracts/my_batch
python -m pipeline.runner --env-file ../.env
```

## Pipeline Stages

The runner performs these stages:

1. `fetch_articles`
   Fetches new articles from Scopus based on `queries.yaml`.

2. `extract_methods`
   Finds ML method names in abstracts using the method dictionary.

3. `classify_paradigm`
   Classifies articles using the keyword files in `paradigm-keywords/`.

4. `upload_postgres`
   Uploads abstracts and embeddings to PostgreSQL.

5. `upload_graphdb`
   Builds Turtle data and uploads it to GraphDB.

## Batch Outputs

Each batch folder can contain:

```text
abstracts_dataset.csv
abstracts_with_ml_methods.csv
abstracts_with_ml_paradigm.csv
out.ttl
fetch_article_summary.json
upload_summary.json
```

These files make it easier to inspect what happened in a run.

## Queries

Scopus queries are stored in:

```text
article-retrieval/queries.yaml
```

Each query should have an `id` and a `query`.

## Older Scripts and Notebooks

The `scripts/` folder contains notebooks and an older query runner:

```text
scripts/run_queries.py
scripts/ml_methods_extraction.ipynb
scripts/ml_paradigm_keyword_classification.ipynb
scripts/ml_paradigm_scibert_classification.ipynb
```

Use `pipeline/runner.py` for the main workflow unless you specifically need one of the older notebooks.

## Notes

- The pipeline uses Scopus through `pybliometrics`.
- Scopus access depends on API key permissions and quota.
- Use `--dry-run` before a real upload if you want to inspect outputs first.
- `--graphdb-optional` lets the pipeline continue if GraphDB upload fails.
