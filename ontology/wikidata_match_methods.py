# Script to match ML approaches without data for rdfs:comment (description) and rdfs:seeAlso (wikidata link)
# This script reads the TTL file with missing methods, extracts the method labels, and queries the Wikidata API to find potential matches. It scores candidates based on label similarity and description relevance, and outputs a JSON file with the results for manual review.

import json
import re
from difflib import SequenceMatcher
from pathlib import Path

import requests


TTL_FILE = Path("ontology/ttl-files/ml-ontology-missing-methods-ml_approach.ttl")
OUTPUT_FILE = Path("ontology/1.omg")
SEARCH_URL = "https://www.wikidata.org/w/api.php"
HEADERS = {"User-Agent": "MLguide Wikidata matcher/1.0"}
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
    response = requests.get(SEARCH_URL, params=params, headers=HEADERS, timeout=30)
    response.raise_for_status()
    data = response.json()
    return data.get("search", [])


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
    score = 0.0
    for term in ML_TERMS:
        if term in text:
            score += 0.12 if " " in term else 0.08
    return min(score, 1.0)


def score_candidate(query_label, candidate):
    candidate_label = candidate.get("label", "")
    candidate_description = candidate.get("description", "")
    similarity = label_score(query_label, candidate_label)
    relevance = description_score(candidate_description)
    score = round((0.7 * similarity) + (0.3 * relevance), 4)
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
        error = None
    except requests.RequestException as exc:
        raw_candidates = []
        error = str(exc)

    scored_candidates = []

    for candidate in raw_candidates:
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
        "method_count": len(methods),
        "unmatched_methods": unmatched,
        "low_confidence_methods": low_confidence,
        "results": results,
    }

    OUTPUT_FILE.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
