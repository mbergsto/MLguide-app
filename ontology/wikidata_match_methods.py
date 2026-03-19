# Script to match ML approaches without data for rdfs:comment (description) and rdfs:seeAlso (wikidata link)
# This script reads the TTL file with missing methods, extracts the method labels, and queries the Wikidata API to find potential matches. 
# It scores candidates based on label similarity and description relevance, and outputs a JSON file with the results for manual review.
# Skipping methods that are likely to be articles based on their instance types or descriptions, because we are only interested in definitions of methods, not articles about them.

import json
import re
import time
from difflib import SequenceMatcher
from pathlib import Path

import requests


TTL_FILE = Path("ontology/ttl-files/ml-ontology-missing-methods-ml_approach.ttl")
OUTPUT_FILE = Path("ontology/wikidata-output/wikidata_output_5.json")
SELECTED_OUTPUT_FILE = Path("ontology/wikidata-output/wikidata_selected_5.json")
SEARCH_URL = "https://www.wikidata.org/w/api.php"
HEADERS = {"User-Agent": "MLguide Wikidata matcher/1.0"}
ARTICLE_TYPE_IDS = {
    "Q732577",    # article
    "Q13442814",  # scholarly article
    "Q18918145",  # academic journal article
}
ML_TERMS = {
    "machine learning",
    "algorithm",
    "neural network",
    "deep learning",
    "reinforcement learning",
    "classification",
    "regression",
    "clustering",
    "dimensionality reduction",
    "artificial intelligence",
    "statistical model",
    "computer vision",
    "natural language",
    "time series",
    "optimization",
    "forecasting",
    "anomaly detection",
}
LOW_CONFIDENCE_SCORE = 0.60
UNCLEAR_MARGIN = 0.08
REQUEST_DELAY = 0.3
MAX_RETRIES = 4
SESSION = requests.Session()
INSTANCE_CACHE = {}


def normalize(text):
    text = text.lower().strip()
    text = text.replace("-", " ")
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text


def parse_methods(ttl_text):
    pattern = re.compile(
        r"(?P<uri>:[A-Za-z0-9_]+)\s+a\s+:ML_approach\s*;\s*"
        r'skos:prefLabel\s+"(?P<label>[^"]+)"\s*\.',
        re.MULTILINE,
    )
    methods = []
    for match in pattern.finditer(ttl_text):
        methods.append(
            {
                "local_uri": match.group("uri"),
                "prefLabel": match.group("label"),
            }
        )
    return methods


def api_get(params):
    for attempt in range(MAX_RETRIES):
        time.sleep(REQUEST_DELAY)
        response = SESSION.get(SEARCH_URL, params=params, headers=HEADERS, timeout=30)

        if response.status_code != 429:
            response.raise_for_status()
            return response.json()

        retry_after = response.headers.get("Retry-After")
        wait_time = float(retry_after) if retry_after else REQUEST_DELAY * (2 ** (attempt + 1))
        time.sleep(wait_time)

    response.raise_for_status()
    return {}


def fetch_candidates(label, limit=5):
    params = {
        "action": "wbsearchentities",
        "format": "json",
        "language": "en",
        "uselang": "en",
        "type": "item",
        "limit": limit,
        "search": label,
    }
    data = api_get(params)
    return data.get("search", [])


def fetch_instance_map(qids):
    if not qids:
        return {}

    missing_qids = [qid for qid in qids if qid not in INSTANCE_CACHE]
    if not missing_qids:
        return {qid: INSTANCE_CACHE.get(qid, []) for qid in qids}

    params = {
        "action": "wbgetentities",
        "format": "json",
        "ids": "|".join(missing_qids),
        "props": "claims",
    }
    data = api_get(params)

    for qid, entity in data.get("entities", {}).items():
        values = []
        claims = entity.get("claims", {}).get("P31", [])
        for claim in claims:
            mainsnak = claim.get("mainsnak", {})
            datavalue = mainsnak.get("datavalue", {})
            value = datavalue.get("value", {})
            if isinstance(value, dict):
                entity_id = value.get("id")
                if entity_id:
                    values.append(entity_id)
        INSTANCE_CACHE[qid] = values

    return {qid: INSTANCE_CACHE.get(qid, []) for qid in qids}


def is_article_candidate(candidate, instance_map):
    qid = candidate["id"]
    instance_ids = set(instance_map.get(qid, []))
    if instance_ids & ARTICLE_TYPE_IDS:
        return True

    description = normalize(candidate.get("description", ""))
    return "article" in description or "journal" in description


def label_score(query_label, candidate_label):
    query = normalize(query_label)
    candidate = normalize(candidate_label)
    if not candidate:
        return 0.0
    if query == candidate:
        return 1.0
    if query.replace(" ", "") == candidate.replace(" ", ""):
        return 0.96
    if query in candidate or candidate in query:
        return 0.9
    return SequenceMatcher(None, query, candidate).ratio()


def description_score(description):
    if not description:
        return 0.0
    text = normalize(description)
    for term in ML_TERMS:
        if term in text:
            return 1.0
    return 0.0


def score_candidate(query_label, candidate):
    candidate_label = candidate.get("label", "")
    candidate_description = candidate.get("description", "")
    similarity = label_score(query_label, candidate_label)
    relevance = description_score(candidate_description)
    score = round((0.6 * similarity) + (0.4 * relevance), 4)
    return score, similarity, relevance


def choose_candidates(scored_candidates):
    if not scored_candidates:
        return [], True

    best_score = scored_candidates[0]["matching_score"]
    selected = [scored_candidates[0]]

    for candidate in scored_candidates[1:]:
        if best_score - candidate["matching_score"] <= UNCLEAR_MARGIN:
            selected.append(candidate)

    low_confidence = best_score < LOW_CONFIDENCE_SCORE
    return selected, low_confidence


def build_method_result(method):
    try:
        raw_candidates = fetch_candidates(method["prefLabel"])
        instance_map = fetch_instance_map([candidate["id"] for candidate in raw_candidates])
        error = None
    except requests.RequestException as exc:
        raw_candidates = []
        instance_map = {}
        error = str(exc)

    scored_candidates = []

    for candidate in raw_candidates:
        if is_article_candidate(candidate, instance_map):
            continue
        score, similarity, relevance = score_candidate(method["prefLabel"], candidate)
        scored_candidates.append(
            {
                "qid": candidate["id"],
                "uri": f"https://www.wikidata.org/entity/{candidate['id']}",
                "label": candidate.get("label", ""),
                "description": candidate.get("description", ""),
                "matching_score": score,
                "label_similarity": round(similarity, 4),
                "description_relevance": round(relevance, 4),
            }
        )

    scored_candidates.sort(key=lambda item: item["matching_score"], reverse=True)
    selected_candidates, low_confidence = choose_candidates(scored_candidates)

    return {
        "local_uri": method["local_uri"],
        "prefLabel": method["prefLabel"],
        "selected_candidates": selected_candidates,
        "all_candidates": scored_candidates,
        "low_confidence": low_confidence,
        "unmatched": len(scored_candidates) == 0,
        "error": error,
    }


def main():
    ttl_text = TTL_FILE.read_text(encoding="utf-8")
    methods = parse_methods(ttl_text)
    results = []

    for method in methods:
        results.append(build_method_result(method))

    unmatched = [item["local_uri"] for item in results if item["unmatched"]]
    low_confidence = [item["local_uri"] for item in results if item["low_confidence"]]

    payload = {
        "source_file": str(TTL_FILE),
        "output_file": str(OUTPUT_FILE),
        "selected_output_file": str(SELECTED_OUTPUT_FILE),
        "method_count": len(methods),
        "unmatched_methods": unmatched,
        "low_confidence_methods": low_confidence,
        "results": results,
    }

    selected_payload = []
    for item in results:
        selected_payload.append(
            {
                "local_uri": item["local_uri"],
                "prefLabel": item["prefLabel"],
                "selected_candidates": [
                    {
                        "label": candidate["label"],
                        "description": candidate["description"],
                        "uri": candidate["uri"],
                    }
                    for candidate in item["selected_candidates"]
                ],
            }
        )

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    SELECTED_OUTPUT_FILE.write_text(
        json.dumps(selected_payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
