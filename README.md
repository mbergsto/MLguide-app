# MLguide

MLguide is a thesis project for recommending machine learning methods.

The project combines:

- a **FastAPI backend** for recommendation logic and API endpoints
- a **Streamlit frontend** for the user interface
- a **GraphDB ontology** with machine learning methods, tasks, and article links
- a **PostgreSQL/pgvector database** for abstracts, embeddings, users, feedback, and events
- an **article retrieval pipeline** for collecting and processing article metadata
- analysis notebooks and diagrams used during the thesis work

Related work is in the `ML-catalogue` repository.

## Demo Video

https://github.com/user-attachments/assets/dc3b4c38-18fd-4e46-8597-667e920b1867

## Repository Structure

```text
.
+-- backend/             FastAPI API, services, schemas, and persistence layer
+-- frontend/            Streamlit application
+-- article-retrieval/   Scopus retrieval and article processing pipeline
+-- ontology/            TTL ontology files, SPARQL updates, Wikidata matching
+-- postgres/            SQL updates and upload scripts for PostgreSQL
+-- analysis/            Analysis notebooks
+-- diagrams/            Flowcharts and sequence diagrams
+-- docker-compose.yml   Local Docker setup
```

Each main part has its own README with more details:

- [Backend](backend/README.md)
- [Frontend](frontend/README.md)
- [Article retrieval](article-retrieval/README.md)
- [Ontology](ontology/README.md)
- [Postgres](postgres/README.md)
- [Analysis](analysis/README.md)

## Requirements

- Python 3.10+
- Docker and Docker Compose
- GraphDB, either through Docker Compose or a local installation
- PostgreSQL with pgvector, either through Docker Compose or a local installation

Some workflows also need:

- a Scopus API key for article retrieval
- a GitHub token if generated notebooks should be pushed to GitHub

## Environment Setup

Create a local `.env` file from the example:

```bash
cp .env.docker.example .env
```

Then fill in the missing values:

```text
POSTGRES_USER=
POSTGRES_PASSWORD=
POSTGRES_DB=
DATABASE_URL=
SECRET_KEY=
SCOPUS_API_KEY=
```

For Docker, `DATABASE_URL` should point to the `db` service. Example:

```text
DATABASE_URL=postgresql://user:password@db:5432/database
```

For local development outside Docker, it usually points to localhost:

```text
DATABASE_URL=postgresql://user:password@127.0.0.1:5432/database
```

## Running With Docker

Start the main services:

```bash
docker compose up --build
```

This starts:

- GraphDB on <http://localhost:7200>
- PostgreSQL/pgvector on `127.0.0.1:5432`
- the backend inside Docker
- the frontend on <http://localhost:8501>

The frontend is the main entry point for using the application.

## Running Locally

You can also run the backend and frontend directly from Python virtual environments.

Backend:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

Frontend:

```bash
cd frontend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app/home_page.py
```

When running locally, make sure `.env` points to the correct GraphDB and PostgreSQL URLs.

## Data Flow

At a high level:

1. Article queries are defined in `article-retrieval/queries.yaml`.
2. The article retrieval pipeline fetches articles from Scopus.
3. The pipeline extracts ML methods and classifies ML paradigms.
4. Article abstracts and embeddings are stored in PostgreSQL.
5. Article and method links are uploaded to GraphDB.
6. The backend services read from GraphDB and PostgreSQL through persistence repositories.
7. The frontend calls the backend and displays recommendations.

## Notes

- Generated batches from the article pipeline are stored in `article-retrieval/abstracts/`.
- SQL updates live in `postgres/sql/update/` before they are applied.
- SPARQL updates live in `ontology/sparql/update/` before they are applied.
- The `done/` folders contain updates that have already been applied.
