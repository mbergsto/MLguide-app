# Backend

The backend is a FastAPI application.

It provides API endpoints for:

- GraphDB health checks
- metadata used by the frontend
- method recommendations
- method details and ranked articles
- users and saved searches
- activity events
- method feedback

The backend reads from GraphDB and PostgreSQL.

## Main Files

```text
backend/
+-- main.py                 FastAPI app entry point
+-- app/routers/            API route definitions
+-- app/services/           Business logic
+-- app/schemas/            Pydantic request/response models
+-- app/persistence/        GraphDB and PostgreSQL access
+-- app/core/settings.py    Environment-based settings
+-- app/persistence/graphdb.py   GraphDB client
+-- app/persistence/postgres.py  PostgreSQL connection helper
+-- requirements.txt        Python dependencies
+-- Dockerfile              Docker image for the backend
```

## Environment Variables

The backend reads settings from environment variables or from `../.env`.

Important variables:

```text
GRAPHDB_BASE_URL=http://127.0.0.1:7200
GRAPHDB_REPO_ID=ML-Ontology
DATABASE_URL=postgresql://user:password@127.0.0.1:5432/database
EMBEDDING_MODEL_NAME=sentence-transformers/all-mpnet-base-v2
SECRET_KEY=change-me
```

There are also ranking settings in `app/core/settings.py`, such as weights, cache size, and model names.

## Local Setup

From the repository root:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

The backend runs at:

```text
http://localhost:8000
```

## Docker Setup

The backend is included in the root `docker-compose.yml`.

From the repository root:

```bash
docker compose up --build backend
```

Inside Docker, the backend uses service names:

```text
GRAPHDB_BASE_URL=http://graphdb:7200
DATABASE_URL=postgresql://user:password@db:5432/database
```

## API Areas

The app registers these route groups:

```text
/sparql
/meta
/recommendations
/users
/events
/feedback
```

`/sparql` only exposes a GraphDB health route. It is not a general SPARQL query API.

Useful endpoints include:

```text
GET  /sparql/health
GET  /meta/areas
GET  /meta/tasks
POST /recommendations
POST /recommendations/details
POST /recommendations/details/ranked-articles
POST /users/login
```

FastAPI also provides generated API docs when the server is running:

```text
http://localhost:8000/docs
```

## Notes

- Services contain business flow.
- Persistence repositories contain GraphDB and PostgreSQL access.
- GraphDB repository files use `_graphdb_repository.py`.
- PostgreSQL repository files use `_pg_repository.py`.
- The recommendation service uses GraphDB for ontology-based matching.
- Article ranking uses PostgreSQL/pgvector embeddings.
- Some tables are created by service code when needed, but database setup should still be kept in SQL updates where possible.
- Large ML models may be downloaded the first time ranking code is used.
