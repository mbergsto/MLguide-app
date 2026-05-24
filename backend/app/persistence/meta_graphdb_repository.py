# GraphDB queries for metadata filter options.

from __future__ import annotations

from typing import Any

from app.persistence.graphdb import GraphDBClient
from app.services.sparql_templates import PREFIXES


def select_areas(db: GraphDBClient) -> dict[str, Any]:
    query = PREFIXES + """
    SELECT ?iri ?label WHERE {
      ?iri a :ML_area ;
           skos:prefLabel ?label .
    } ORDER BY LCASE(STR(?label))
    """
    return db.select(query)


def select_tasks(db: GraphDBClient, area_iri: str | None = None) -> dict[str, Any]:
    area_filter = ""
    if area_iri:
        area_filter = f"""
      ?iri :belongs_to <{area_iri}> .
        """

    query = PREFIXES + f"""
    SELECT ?iri ?label (SAMPLE(?familyIri) AS ?familyIri) (SAMPLE(?familyLabel) AS ?familyLabel) (SAMPLE(?familyKey) AS ?familyKey) WHERE {{
      ?iri a :ML_task ;
           skos:prefLabel ?label .
      FILTER EXISTS {{ ?approach a :ML_approach ; :used_for ?iri . }}
      OPTIONAL {{
        ?iri :has_family ?familyIri .
        OPTIONAL {{ ?familyIri skos:prefLabel ?familyLabel . }}
        BIND(REPLACE(REPLACE(STR(?familyIri), "^.*/", ""), "_family$", "") AS ?familyKey)
      }}
      {area_filter}
    }} GROUP BY ?iri ?label ORDER BY LCASE(STR(?label))
    """
    return db.select(query)


def select_dataset_types(db: GraphDBClient) -> dict[str, Any]:
    query = PREFIXES + """
    SELECT DISTINCT ?iri ?label WHERE {
      ?task a :ML_task ;
            :has_dataset_type ?iri .
      ?approach a :ML_approach ;
                :used_for ?task .
      ?iri a :Enum ;
           skos:prefLabel ?label .
    } ORDER BY LCASE(STR(?label))
    """
    return db.select(query)


def select_conditions(db: GraphDBClient) -> dict[str, Any]:
    query = PREFIXES + """
    SELECT DISTINCT ?iri ?label WHERE {
      { ?a :possible_if ?iri . }
      UNION
      { ?a :not_possible_if ?iri . }
      ?iri a :Enum ;
           skos:prefLabel ?label .
    } ORDER BY LCASE(STR(?label))
    """
    return db.select(query)


def select_performance(db: GraphDBClient) -> dict[str, Any]:
    query = PREFIXES + """
    SELECT DISTINCT ?iri ?label WHERE {
      ?a :performance ?iri .
      ?iri a :Enum ;
           skos:prefLabel ?label .
    } ORDER BY LCASE(STR(?label))
    """
    return db.select(query)
