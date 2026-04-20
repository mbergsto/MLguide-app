# Frontend

The frontend is a Streamlit application.

It lets users:

- describe a machine learning problem
- choose areas, tasks, dataset types, and performance goals
- get recommended ML methods
- open method details
- see ranked articles for a method
- save searches
- send method feedback

The frontend talks to the backend API.

## Main Files

```text
frontend/
+-- app/home_page.py                  Streamlit entry point
+-- app/pages/method_details.py       Method details page
+-- app/config/config.py              Frontend settings
+-- app/integrations/api.py           Backend API client
+-- app/integrations/github_notebook_client.py  GitHub notebook upload client
+-- app/services/                     Frontend service layer
+-- app/ui/                           Streamlit UI rendering code
+-- app/utils/state_helpers.py        Streamlit session state helpers
+-- app/models/models.py              Pydantic frontend models
+-- templates/                        Notebook and method templates
+-- requirements.txt                  Python dependencies
+-- Dockerfile                        Docker image for the frontend
```

## Environment Variables

The frontend reads settings from environment variables or from `../.env`.

Important variables:

```text
BACKEND_URL=http://localhost:8000
HTTP_TIMEOUT_SECONDS=30.0
META_CACHE_TTL_SECONDS=3600
MAX_RESULTS_DEFAULT=10
GITHUB_TOKEN=
NOTEBOOKS_REPO_NAME=mbergsto/generated-notebooks-mlguide
NOTEBOOKS_REPO_BRANCH=main
```

`GITHUB_TOKEN` is optional. It is used by the GitHub notebook integration.

## Local Setup

From the repository root:

```bash
cd frontend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app/home_page.py
```

The frontend runs at:

```text
http://localhost:8501
```

Make sure the backend is also running.

## Docker Setup

The frontend is included in the root `docker-compose.yml`.

From the repository root:

```bash
docker compose up --build frontend
```

Inside Docker, the default backend URL is:

```text
http://backend:8000
```

## Templates

Notebook templates are stored in:

```text
frontend/templates/notebooks/
```

They are grouped by task type, for example:

```text
classification/
regression/
time_series/
feature_engineering/
ranking_recommendation_similarity/
```

The frontend uses these templates when building generated notebook content.

## Notes

- `app/integrations/api.py` contains the client wrapper for backend calls.
- `app/config/config.py` is the first place to check when changing frontend settings.
- `app/ui/` should stay focused on rendering Streamlit UI.
- `app/services/` contains frontend logic for API calls, feedback payloads, notebooks, saved searches, and method details.
