import requests
from fastapi import HTTPException

from app.graphdb import GraphDBClient
from app.services.sparql_templates import PREFIXES
from app.services.sparql_results import bindings_to_rows, rows_to_options


def _run_select(db: GraphDBClient, sparql: str):
    try:
        return db.select(sparql)
    except requests.HTTPError as e:
        detail = getattr(getattr(e, "response", None), "text", str(e))
        raise HTTPException(status_code=502, detail=f"GraphDB error: {detail}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def _select_options(db: GraphDBClient, sparql: str):
    raw = _run_select(db, sparql)
    return rows_to_options(bindings_to_rows(raw))


def get_areas(db: GraphDBClient):
    q = PREFIXES + """
    SELECT ?iri ?label WHERE {
      ?iri a :ML_area ;
           skos:prefLabel ?label .
    } ORDER BY LCASE(STR(?label))
    """
    return _select_options(db, q)


def get_tasks(db: GraphDBClient, area_iri: str | None = None):
    area_filter = ""
    if area_iri:
        area_filter = f"""
      ?iri :belongs_to <{area_iri}> .
        """

    q = PREFIXES + f"""
    SELECT DISTINCT ?iri ?label ?familyIri ?familyLabel ?familyKey WHERE {{
      ?iri a :ML_task ;
           skos:prefLabel ?label .
      ?approach a :ML_approach ;
                :used_for ?iri .
      OPTIONAL {{
        ?iri :has_family ?familyIri .
        OPTIONAL {{ ?familyIri skos:prefLabel ?familyLabel . }}
        BIND(REPLACE(REPLACE(STR(?familyIri), "^.*/", ""), "_family$", "") AS ?familyKey)
      }}
      {area_filter}
    }} ORDER BY LCASE(STR(?label))
    """
    return _select_options(db, q)


def get_dataset_types(db: GraphDBClient):
    q = PREFIXES + """
    SELECT DISTINCT ?iri ?label WHERE {
      ?task a :ML_task ;
            :has_dataset_type ?iri .
      ?approach a :ML_approach ;
                :used_for ?task .
      ?iri a :Enum ;
           skos:prefLabel ?label .
    } ORDER BY LCASE(STR(?label))
    """
    return _select_options(db, q)


def get_conditions(db: GraphDBClient):
    q = PREFIXES + """
    SELECT DISTINCT ?iri ?label WHERE {
      { ?a :possible_if ?iri . }
      UNION
      { ?a :not_possible_if ?iri . }
      ?iri a :Enum ;
           skos:prefLabel ?label .
    } ORDER BY LCASE(STR(?label))
    """
    return _select_options(db, q)


def get_performance(db: GraphDBClient):
    q = PREFIXES + """
    SELECT DISTINCT ?iri ?label WHERE {
      ?a :performance ?iri .
      ?iri a :Enum ;
           skos:prefLabel ?label .
    } ORDER BY LCASE(STR(?label))
    """
    return _select_options(db, q)
