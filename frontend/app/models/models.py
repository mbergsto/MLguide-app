from __future__ import annotations

from pydantic import BaseModel, Field
from typing import Any, Optional, List, Dict

class MetaData(BaseModel):
    areas: List[str]
    tasks: List[str]
    dataset_type: List[str]
    conditions: List[str]
    performancePrefs: List[str]
    
class Option(BaseModel):
    iri: str
    label: str
    familyIri: str | None = None
    familyLabel: str | None = None
    familyKey: str | None = None
    
class RecommendationRequest(BaseModel):
    problem_text: str | None = None
    area_iri: str | None = None
    max_results: int = Field(default=10, ge=1)
    task_iri: str | None = None
    performance_prefs: list[str] = Field(default_factory=list)
    dataset_type_iri: str | None = None
    
class RecommendationItem(BaseModel):
    method: str | None = None
    methodLabel: str | None = None
    approach: str | None = None
    approachLabel: str | None = None
    supportingArticles: int | None = None
    performanceMatches: int | None = None
    performanceLabels: str | None = None
    taskMatch: int | None = None
    datasetTypeMatch: int | None = None
    noteLabels: str | None = None
    
class ArticleItem(BaseModel):
    article: str | None = None
    doi: str
    label: str | None = None


class ActivityEventCreate(BaseModel):
    session_id: str
    event_type: str
    event_name: str


class ActivityEvent(ActivityEventCreate):
    id: int
    created_at: str


class MethodFeedbackCreate(BaseModel):
    session_id: str
    user_id: int | None = None
    approach_iri: str
    rating: int = Field(ge=1, le=5)
    problem_text: str | None = None
    area_iri: str | None = None
    task_iri: str | None = None
    dataset_type_iri: str | None = None


class MethodFeedback(MethodFeedbackCreate):
    id: int
    created_at: str


class MatchGroups(BaseModel):
    performance: list[Option] = Field(default_factory=list)
    tasks: list[Option] = Field(default_factory=list)


class MethodContext(BaseModel):
    description: str | None = None
    seeAlso: str | None = None


class RecommendationDetailsResponse(BaseModel):
    approachIri: str
    articles: list[ArticleItem] = Field(default_factory=list)
    context: MethodContext = Field(default_factory=MethodContext)
    matches: MatchGroups


class RecommendationListResponse(BaseModel):
    results: list[RecommendationItem] = Field(default_factory=list)


class UserSession(BaseModel):
    id: int
    username: str
    created_at: str


class SavedSearchPayload(BaseModel):
    problem_text: str | None = None
    area_iri: str | None = None
    max_results: int | None = None
    task_iri: str | None = None
    conditions: list[str] | None = None
    performance_prefs: list[str] | None = None
    dataset_type_iri: str | None = None


class SavedSearch(SavedSearchPayload):
    id: int
    user_id: int
    created_at: str
