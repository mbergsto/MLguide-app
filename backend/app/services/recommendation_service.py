from typing import List, Optional, Literal, Dict, Any
from pydantic import BaseModel, Field

from app.services.sparql_templates import PREFIXES


class RecommendationRequest(BaseModel):
    problem_text: Optional[str] = None
    phase_iri: Optional[str] = None
    cluster_iris: List[str] = Field(default_factory=list)
    paradigm_iri: Optional[str] = None
    max_results: int = Field(default=15, ge=1)
    task_iri: Optional[str] = None
    dataset_type_iri: Optional[str] = None
    conditions: List[str] = []
    performance_prefs: List[str] = []


class RecommendationDetailsRequest(RecommendationRequest):
    approach_iri: str


def _dedupe_nonempty(values: List[str]) -> List[str]:
    seen: set[str] = set()
    result: List[str] = []
    for value in values:
        if not value or value in seen:
            continue
        seen.add(value)
        result.append(value)
    return result


def _values_clause(var_name: str, iris: List[str]) -> str:
    if not iris:
        return ""
    iri_tokens = " ".join(f"<{iri}>" for iri in _dedupe_nonempty(iris))
    return f"VALUES ?{var_name} {{ {iri_tokens} }}"


def build_recommendation_query(req: RecommendationRequest) -> str:
    not_possible = ""
    possible_if = ""
    performance = ""
    task = ""
    dataset_type = ""

    if req.conditions:
        cond_vals = " ".join(f"<{c}>" for c in req.conditions)
        not_possible = f"""
        FILTER NOT EXISTS {{
          ?approach :not_possible_if ?blockedCond .
          VALUES ?blockedCond {{ {cond_vals} }}
        }}
        """
        possible_if = f"""
        OPTIONAL {{
          ?approach :possible_if ?posMatch .
          VALUES ?posMatch {{ {cond_vals} }}
        }}
        """

    if req.performance_prefs:
        perf_vals = " ".join(f"<{p}>" for p in req.performance_prefs)
        performance = f"""
        OPTIONAL {{
          ?approach :performance ?perfMatch .
          VALUES ?perfMatch {{ {perf_vals} }}
        }}
        """

    if req.task_iri:
        task = f"""
        OPTIONAL {{
          ?approach :used_for ?taskMatch .
          FILTER(?taskMatch = <{req.task_iri}>)
        }}
        """

    if req.dataset_type_iri:
        dataset_type = f"""
        OPTIONAL {{
          ?approach :used_for ?datasetTaskMatch .
          ?datasetTaskMatch :has_dataset_type ?datasetTypeMatch .
          FILTER(?datasetTypeMatch = <{req.dataset_type_iri}>)
        }}
        """

    cluster_iris = _dedupe_nonempty(req.cluster_iris)
    context_values: List[str] = []
    article_context_patterns: List[str] = []
    cluster_values_clause = _values_clause("cluster", cluster_iris)
    if cluster_values_clause:
        context_values.insert(0, cluster_values_clause)
        article_context_patterns.insert(0, "?article mla:hasCluster ?cluster .")
    if req.paradigm_iri:
        context_values.append(f"VALUES ?paradigm {{ <{req.paradigm_iri}> }}")
        article_context_patterns.append("?article mla:hasParadigm ?paradigm .")
    if req.phase_iri:
        context_values.insert(0, f"VALUES ?phase {{ <{req.phase_iri}> }}")
        article_context_patterns.insert(0, "?article mla:hasPhase ?phase .")

    context_values_block = "\n      ".join(context_values)
    article_context_block = "\n      ".join(article_context_patterns)

    return PREFIXES + f"""
    SELECT
      ?method ?methodLabel
      ?approach ?approachLabel
      (COUNT(DISTINCT ?article) AS ?supportingArticles)
      (COUNT(DISTINCT ?posMatch) AS ?possibleIfMatches)
      (COUNT(DISTINCT ?perfMatch) AS ?performanceMatches)
      (COUNT(DISTINCT ?taskMatch) AS ?taskMatch)
      (COUNT(DISTINCT ?datasetTaskMatch) AS ?datasetTypeMatch)
    WHERE {{
      {context_values_block}

      ?article a mla:Article ;
              mla:mentionsMethod ?method .
      {article_context_block}

      OPTIONAL {{ ?method rdfs:label ?methodLabel }}

      ?method skos:exactMatch ?approach .
      OPTIONAL {{ ?approach skos:prefLabel ?approachLabel }}

      {not_possible}
      {possible_if}
      {performance}
      {task}
      {dataset_type}
    }}
    GROUP BY ?method ?methodLabel ?approach ?approachLabel
    ORDER BY
      DESC(?taskMatch)
      DESC(?performanceMatches)
      DESC(?datasetTypeMatch)
      DESC(?supportingArticles)
      DESC(?possibleIfMatches)
    LIMIT {req.max_results}
    """


def build_details_articles_query(req: RecommendationDetailsRequest) -> str:
    cluster_iris = _dedupe_nonempty(req.cluster_iris)
    context_values: List[str] = []
    article_context_patterns: List[str] = []
    cluster_values_clause = _values_clause("cluster", cluster_iris)
    if cluster_values_clause:
        context_values.insert(0, cluster_values_clause)
        article_context_patterns.insert(0, "?article mla:hasCluster ?cluster .")
    if req.paradigm_iri:
        context_values.append(f"VALUES ?paradigm {{ <{req.paradigm_iri}> }}")
        article_context_patterns.append("?article mla:hasParadigm ?paradigm .")
    if req.phase_iri:
        context_values.insert(0, f"VALUES ?phase {{ <{req.phase_iri}> }}")
        article_context_patterns.insert(0, "?article mla:hasPhase ?phase .")

    context_values_block = "\n      ".join(context_values)
    article_context_block = "\n      ".join(article_context_patterns)

    return PREFIXES + f"""
    SELECT DISTINCT ?article ?doi ?label WHERE {{
      {context_values_block}

      ?article a mla:Article ;
              mla:mentionsMethod ?method ;
              schema:doi ?doi .
      {article_context_block}
      
      ?method skos:exactMatch <{req.approach_iri}> .

      OPTIONAL {{ ?article dct:title ?label }}
    }}
    ORDER BY LCASE(STR(?doi))
    """


def build_details_matches_query(req: RecommendationDetailsRequest) -> str:
    cond_vals = " ".join(f"<{c}>" for c in req.conditions) if req.conditions else ""
    perf_vals = " ".join(f"<{p}>" for p in req.performance_prefs) if req.performance_prefs else ""

    blocks = []

    if req.conditions:
        blocks.append(f"""
        OPTIONAL {{
          <{req.approach_iri}> :possible_if ?cond .
          VALUES ?cond {{ {cond_vals} }}
          OPTIONAL {{ ?cond skos:prefLabel ?condLabel }}
        }}
        """)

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
    SELECT DISTINCT ?cond ?condLabel ?perf ?perfLabel ?task ?taskLabel WHERE {{
      {where}
    }}
    """
