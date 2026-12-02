"""Tests for the /analysis HTML page shell and OpenAPI exclusion."""

from fastapi.testclient import TestClient

from app.controllers.templating import PLOTLY_JS


def test_analysis_page_shell_renders_form_and_explanations(client: TestClient) -> None:
    response = client.get("/analysis")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]

    html = response.text
    assert PLOTLY_JS in html
    assert 'data-analysis="relationship"' in html
    assert 'data-analysis="groups"' in html
    assert "/static/js/analysis-page.js" in html
    assert "How to read these numbers" in html
    assert "Pearson r" in html
    assert "Controlled slope" in html
    assert "Kruskal&ndash;Wallis H" in html


def test_analysis_page_is_excluded_from_openapi(client: TestClient) -> None:
    schema = client.get("/api/openapi.json").json()
    assert "/analysis" not in schema["paths"]
    assert "/api/analysis/relationship" in schema["paths"]
    assert "/api/analysis/group-comparison" in schema["paths"]
