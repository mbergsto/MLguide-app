# GraphDB health check endpoint.

from fastapi import APIRouter, Depends

from app.dependencies import get_graphdb
from app.persistence.graphdb import GraphDBClient

router = APIRouter()

@router.get("/health")
def health(db: GraphDBClient = Depends(get_graphdb)):
    try:
        db.select("SELECT (1 as ?ok) WHERE {}")
        return {"ok": True, "graphdb_reachable": True}
    except Exception as e:
        return {"ok": False, "graphdb_reachable": False, "error": str(e)}
