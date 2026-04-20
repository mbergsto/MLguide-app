from __future__ import annotations

from pydantic import BaseModel


class SparqlQuery(BaseModel):
    query: str


class SparqlUpdate(BaseModel):
    update: str
