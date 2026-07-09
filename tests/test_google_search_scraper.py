from __future__ import annotations

from data_pipeline.scrapers.google_search_scraper import (
    _extract_listing_details,
    build_google_search_query,
    parse_duckduckgo_search_results,
    parse_google_search_results,
)


def test_build_google_search_query_contains_key_specs() -> None:
    query = build_google_search_query("Tesla", "Model Y", 2022, 60000, "California", 32000)
    assert "Tesla" in query
    assert "Model Y" in query
    assert "2022" in query
    assert "60000" in query
    assert "California" in query
    assert "32000" in query


def test_parse_google_search_results_extracts_title_link_and_snippet() -> None:
    html = """
    <html><body>
      <div class="g">
        <a href="/url?q=https://www.example.com/listing/123"><h3>Used Tesla Model Y</h3></a>
        <div><span>Great value for money</span></div>
      </div>
    </body></html>
    """
    results = parse_google_search_results(html)
    assert len(results) == 1
    assert results[0]["title"] == "Used Tesla Model Y"
    assert results[0]["url"] == "https://www.example.com/listing/123"
    assert "Great value" in results[0]["snippet"]


def test_parse_duckduckgo_search_results_extracts_redirect_url() -> None:
    html = '''
    <div class="result results_links results_links_deep web-result ">
      <div class="links_main links_deep result__body">
        <h2 class="result__title">
          <a rel="nofollow" class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fwww.cargurus.com%2FCars%2Fl-Used%2D2022%2DTesla%2DModel%2DY%2DCalifornia%2Dc32066_L2161&amp;rut=abc">Used 2022 Tesla Model Y for Sale near California - CarGurus</a>
        </h2>
        <div class="result__snippet">Great deals on used Tesla models with cash price under $32,000.</div>
      </div>
    </div>
    '''
    results = parse_duckduckgo_search_results(html)
    assert len(results) == 1
    assert results[0]["title"] == "Used 2022 Tesla Model Y for Sale near California - CarGurus"
    assert results[0]["url"] == "https://www.cargurus.com/Cars/l-Used-2022-Tesla-Model-Y-California-c32066_L2161"
    assert "Great deals" in results[0]["snippet"]


def test_extract_listing_details_from_visible_text() -> None:
    details = _extract_listing_details("2022 Tesla Model Y Long Range AWD from CarGurus • $24,995 • 30k mi • Roseville")
    assert details["price"] == "$24,995"
    assert details["mileage"] == "30k mi"
    assert details["source"] == "CarGurus"
    assert details["location"] == "Roseville"
