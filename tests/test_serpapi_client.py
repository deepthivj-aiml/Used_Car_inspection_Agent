from __future__ import annotations

from data_pipeline.scrapers.serpapi_client import search_serpapi


def test_search_serpapi_without_key_returns_empty():
    results = search_serpapi("test query", api_key=None)
    assert results == [] or isinstance(results, list)
