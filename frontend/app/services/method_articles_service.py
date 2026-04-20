# Help with article search on method pages.

from __future__ import annotations

import json

from domain.models import ArticleItem


def ranked_articles_cache_key(approach_iri: str, request_payload: dict) -> str:
    payload_key = json.dumps(request_payload, sort_keys=True)
    return f"details_ranked_articles::{approach_iri}::{payload_key}"


def filter_articles(articles: list[ArticleItem], query: str) -> list[ArticleItem]:
    clean_query = query.strip().lower()
    if not clean_query:
        return articles
    return [
        article
        for article in articles
        if clean_query in (article.label or "").lower() or clean_query in (article.doi or "").lower()
    ]
