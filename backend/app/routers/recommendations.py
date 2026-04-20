# Routes for recommendations and method detail data.

import logging

import requests
from fastapi import APIRouter, Depends, HTTPException
from requests.exceptions import ReadTimeout, Timeout

from app.dependencies import get_graphdb
from app.persistence.graphdb import GraphDBClient
from app.schemas.recommendations import RecommendationDetailsRequest, RecommendationRequest
from app.services import recommendation_service

logger = logging.getLogger("uvicorn.error")
router = APIRouter()


def _graphdb_http_error(error: requests.HTTPError) -> HTTPException:
    return HTTPException(status_code=502, detail=f"GraphDB error: {error.response.text}")


@router.post("")
def recommend(req: RecommendationRequest, db: GraphDBClient = Depends(get_graphdb)):
    try:
        return recommendation_service.get_recommendations(db, req)
    except requests.HTTPError as exc:
        raise _graphdb_http_error(exc) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/debug/similarity-pre-ranking")
def debug_similarity_pre_ranking(
    req: RecommendationRequest, db: GraphDBClient = Depends(get_graphdb)
):
    try:
        return recommendation_service.get_similarity_debug(db, req)
    except requests.HTTPError as exc:
        raise _graphdb_http_error(exc) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/details")
def details(req: RecommendationDetailsRequest, db: GraphDBClient = Depends(get_graphdb)):
    try:
        return recommendation_service.get_method_details(db, req)
    except (Timeout, ReadTimeout) as exc:
        logger.exception("GraphDB timeout in /details")
        raise HTTPException(status_code=504, detail="GraphDB query timed out") from exc
    except requests.HTTPError as exc:
        logger.exception("GraphDB HTTPError in /details")
        raise _graphdb_http_error(exc) from exc
    except Exception as exc:
        logger.exception("Unhandled error in /details")
        raise HTTPException(status_code=500, detail=f"{type(exc).__name__}: {exc}") from exc


@router.post("/details/ranked-articles")
def details_ranked_articles(
    req: RecommendationDetailsRequest, db: GraphDBClient = Depends(get_graphdb)
):
    try:
        return recommendation_service.get_ranked_articles(db, req)
    except (Timeout, ReadTimeout) as exc:
        logger.exception("GraphDB timeout in /details/ranked-articles")
        raise HTTPException(status_code=504, detail="GraphDB query timed out") from exc
    except requests.HTTPError as exc:
        logger.exception("GraphDB HTTPError in /details/ranked-articles")
        raise _graphdb_http_error(exc) from exc
    except Exception as exc:
        logger.exception("Unhandled error in /details/ranked-articles")
        raise HTTPException(status_code=500, detail=f"{type(exc).__name__}: {exc}") from exc
