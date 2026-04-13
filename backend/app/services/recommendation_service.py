from typing import List, Optional
from pydantic import BaseModel, Field

from app.services.sparql_templates import PREFIXES

SUPPRESS_GENERIC_NEURAL_NETWORK_FILTER = """
      FILTER NOT EXISTS {
        FILTER(LCASE(STR(?methodLabel)) = "neural network")
        ?article mla:mentionsMethod ?specificMethod .
        ?specificMethod rdfs:label ?specificMethodLabel .
        FILTER(?specificMethod != ?method)
        FILTER(CONTAINS(LCASE(STR(?specificMethodLabel)), "neural network"))
        FILTER(LCASE(STR(?specificMethodLabel)) != "neural network")
      }
"""


class RecommendationRequest(BaseModel):
    problem_text: Optional[str] = None
    area_iri: Optional[str] = None
    max_results: int = Field(default=15, ge=1)
    task_iri: Optional[str] = None
    dataset_type_iri: Optional[str] = None
    performance_prefs: List[str] = Field(default_factory=list)


class RecommendationDetailsRequest(RecommendationRequest):
    approach_iri: str

def build_recommendation_query(req: RecommendationRequest, include_limit: bool = True) -> str:
    performance = ""
    task = ""
    dataset_type = ""
    article_area_filter = ""

    if req.performance_prefs:
        perf_vals = " ".join(f"<{p}>" for p in req.performance_prefs)
        performance = f"""
        OPTIONAL {{
          ?approach :performance ?perfMatch .
          VALUES ?perfMatch {{ {perf_vals} }}
          OPTIONAL {{ ?perfMatch skos:prefLabel ?perfMatchLabel }}
        }}
        """

    if req.task_iri:
        task = f"""
        OPTIONAL {{
          ?approach :used_for ?taskMatch .
          FILTER(?taskMatch = <{req.task_iri}>)
        }}
        """

    if req.area_iri:
        article_area_filter = f"""
        VALUES ?area {{ <{req.area_iri}> }}
        ?article mla:ml_area ?area .
        """

    if req.dataset_type_iri:
        dataset_type = f"""
        OPTIONAL {{
          ?approach :used_for ?datasetTaskMatch .
          ?datasetTaskMatch :has_dataset_type ?datasetTypeMatch .
          FILTER(?datasetTypeMatch = <{req.dataset_type_iri}>)
        }}
        """

    limit_clause = f"LIMIT {req.max_results}" if include_limit else ""

    return PREFIXES + f"""
    SELECT
      ?method ?methodLabel
      ?approach ?approachLabel
      (COUNT(DISTINCT ?article) AS ?supportingArticles)
      (COUNT(DISTINCT ?perfMatch) AS ?performanceMatches)
      (GROUP_CONCAT(DISTINCT COALESCE(?perfMatchLabel, STR(?perfMatch)); separator=" || ") AS ?performanceLabels)
      (COUNT(DISTINCT ?taskMatch) AS ?taskMatch)
      (COUNT(DISTINCT ?datasetTaskMatch) AS ?datasetTypeMatch)
      (SAMPLE(?noteLabels) AS ?noteLabels)
    WHERE {{
      ?article a mla:Article ;
              mla:mentionsMethod ?method .
      {article_area_filter}

      OPTIONAL {{ ?method rdfs:label ?methodLabel }}
      {SUPPRESS_GENERIC_NEURAL_NETWORK_FILTER}

      ?method skos:exactMatch ?approach .
      OPTIONAL {{ ?approach skos:prefLabel ?approachLabel }}

      {performance}
      {task}
      {dataset_type}

      OPTIONAL {{
        SELECT ?approach
               (GROUP_CONCAT(DISTINCT ?noteEntry; separator=" || ") AS ?noteLabels)
        WHERE {{
          VALUES (?rel ?relLabel) {{
            (:possible_if "Possible if")
            (:not_possible_if "Not possible if")
            (:recommended_if "Recommended if")
            (:not_recommended_if "Not recommended if")
          }}
          ?approach ?rel ?condAny .
          OPTIONAL {{ ?condAny skos:prefLabel ?condAnyLabel }}
          BIND(COALESCE(?condAnyLabel, STR(?condAny)) AS ?condText)
          BIND(CONCAT(?relLabel, ": ", ?condText) AS ?noteEntry)
        }}
        GROUP BY ?approach
      }}
    }}
    GROUP BY ?method ?methodLabel ?approach ?approachLabel
    ORDER BY
      DESC(?taskMatch)
      DESC(?performanceMatches)
      DESC(?datasetTypeMatch)
      DESC(?supportingArticles)
    {limit_clause}
    """


def build_details_articles_query(req: RecommendationDetailsRequest) -> str:
    article_area_filter = ""
    if req.area_iri:
        article_area_filter = f"""
        VALUES ?area {{ <{req.area_iri}> }}
        ?article mla:ml_area ?area .
        """

    return PREFIXES + f"""
    SELECT DISTINCT ?article ?doi ?label WHERE {{
      ?article a mla:Article ;
              mla:mentionsMethod ?method ;
              schema:doi ?doi .
      {article_area_filter}
      
      ?method skos:exactMatch <{req.approach_iri}> .
      OPTIONAL {{ ?method rdfs:label ?methodLabel }}
      {SUPPRESS_GENERIC_NEURAL_NETWORK_FILTER}

      OPTIONAL {{ ?article dct:title ?label }}
    }}
    ORDER BY LCASE(STR(?doi))
    """


def build_details_matches_query(req: RecommendationDetailsRequest) -> str:
    perf_vals = " ".join(f"<{p}>" for p in req.performance_prefs) if req.performance_prefs else ""

    blocks = []

    if req.performance_prefs:
        blocks.append(f"""
        OPTIONAL {{
          <{req.approach_iri}> :performance ?perf .
          VALUES ?perf {{ {perf_vals} }}
          OPTIONAL {{ ?perf skos:prefLabel ?perfLabel }}
        }}
        """)

    if req.task_iri:
        blocks.append(f"""
        OPTIONAL {{
          <{req.approach_iri}> :used_for ?task .
          FILTER(?task = <{req.task_iri}>)
          OPTIONAL {{ ?task skos:prefLabel ?taskLabel }}
        }}
        """)

    where = "\n".join(blocks) if blocks else ""

    return PREFIXES + f"""
    SELECT DISTINCT ?perf ?perfLabel ?task ?taskLabel WHERE {{
      {where}
    }}
    """


def build_details_context_query(req: RecommendationDetailsRequest) -> str:
    return PREFIXES + f"""
    SELECT
      (SAMPLE(?commentRaw) AS ?description)
      (SAMPLE(STR(?seeAlsoRaw)) AS ?seeAlso)
    WHERE {{
      OPTIONAL {{ <{req.approach_iri}> rdfs:comment ?commentRaw }}
      OPTIONAL {{ <{req.approach_iri}> rdfs:seeAlso ?seeAlsoRaw }}
    }}
    """


def build_similarity_articles_methods_query(req: RecommendationRequest) -> str:
    article_area_filter = ""
    if req.area_iri:
        article_area_filter = f"""
        VALUES ?area {{ <{req.area_iri}> }}
        ?article mla:ml_area ?area .
        """

    return PREFIXES + f"""
    SELECT DISTINCT
      ?article
      ?doi
      ?articleLabel
      ?method
      ?methodLabel
      ?approach
      ?approachLabel
    WHERE {{
      ?article a mla:Article ;
              mla:mentionsMethod ?method ;
              schema:doi ?doi .
      {article_area_filter}

      ?method skos:exactMatch ?approach .
      OPTIONAL {{ ?article dct:title ?articleLabel }}
      OPTIONAL {{ ?method rdfs:label ?methodLabel }}
      {SUPPRESS_GENERIC_NEURAL_NETWORK_FILTER}
      OPTIONAL {{ ?approach skos:prefLabel ?approachLabel }}
    }}
    """
