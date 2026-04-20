# Routes for metadata options used by the frontend filters.

import requests
from fastapi import APIRouter, Depends, HTTPException

from app.dependencies import get_graphdb
from app.persistence.graphdb import GraphDBClient
from app.services import meta_service

router = APIRouter()


def _run_meta(call):
    try:
        return call()
    except requests.HTTPError as exc:
        detail = getattr(getattr(exc, "response", None), "text", str(exc))
        raise HTTPException(status_code=502, detail=f"GraphDB error: {detail}") from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/areas")
def areas(db: GraphDBClient = Depends(get_graphdb)):
    return _run_meta(lambda: meta_service.get_areas(db))


@router.get("/tasks")
def tasks(area_iri: str | None = None, db: GraphDBClient = Depends(get_graphdb)):
    return _run_meta(lambda: meta_service.get_tasks(db, area_iri=area_iri))


@router.get("/enums/dataset-types")
def dataset_types(db: GraphDBClient = Depends(get_graphdb)):
    return _run_meta(lambda: meta_service.get_dataset_types(db))


@router.get("/enums/conditions")
def conditions(db: GraphDBClient = Depends(get_graphdb)):
    return _run_meta(lambda: meta_service.get_conditions(db))


@router.get("/enums/performance")
def performance(db: GraphDBClient = Depends(get_graphdb)):
    return _run_meta(lambda: meta_service.get_performance(db))
