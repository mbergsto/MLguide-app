from fastapi import APIRouter, Depends

from app.dependencies import get_graphdb
from app.graphdb import GraphDBClient
from app.services import meta_service

router = APIRouter()


@router.get("/areas")
def areas(db: GraphDBClient = Depends(get_graphdb)):
    return meta_service.get_areas(db)


@router.get("/tasks")
def tasks(area_iri: str | None = None, db: GraphDBClient = Depends(get_graphdb)):
    return meta_service.get_tasks(db, area_iri=area_iri)


@router.get("/enums/dataset-types")
def dataset_types(db: GraphDBClient = Depends(get_graphdb)):
    return meta_service.get_dataset_types(db)


@router.get("/enums/conditions")
def conditions(db: GraphDBClient = Depends(get_graphdb)):
    return meta_service.get_conditions(db)


@router.get("/enums/performance")
def performance(db: GraphDBClient = Depends(get_graphdb)):
    return meta_service.get_performance(db)
