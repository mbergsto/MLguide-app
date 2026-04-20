# GraphDB health check endpoint.

from fastapi import APIRouter, Depends

from app.dependencies import get_graphdb
from app.persistence.graphdb import GraphDBClient
from app.persistence.graphdb_health_repository import select_health

router = APIRouter()

@router.get("/health")
def health(db: GraphDBClient = Depends(get_graphdb)):
    try:
        select_health(db)
        return {"ok": True, "graphdb_reachable": True}
    except Exception as e:
        return {"ok": False, "graphdb_reachable": False, "error": str(e)}
