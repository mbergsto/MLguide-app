# Business logic for metadata filter options.

from app.persistence.graphdb import GraphDBClient
from app.persistence.meta_graphdb_repository import (
    select_areas,
    select_conditions,
    select_dataset_types,
    select_performance,
    select_tasks,
)
from app.services.sparql_results import bindings_to_rows, rows_to_options


def _to_options(raw: dict):
    return rows_to_options(bindings_to_rows(raw))


def get_areas(db: GraphDBClient):
    return _to_options(select_areas(db))


def get_tasks(db: GraphDBClient, area_iri: str | None = None):
    return _to_options(select_tasks(db, area_iri))


def get_dataset_types(db: GraphDBClient):
    return _to_options(select_dataset_types(db))


def get_conditions(db: GraphDBClient):
    return _to_options(select_conditions(db))


def get_performance(db: GraphDBClient):
    return _to_options(select_performance(db))
