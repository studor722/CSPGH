"""Tests for the /classification HTML page shell and OpenAPI exclusion."""

from fastapi.testclient import TestClient

from app.controllers.templating import PLOTLY_JS


def test_classification_page_shell_renders_controls_and_explanations(
    client: TestClient,
) -> None:
    response = client.get("/classification")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]

    html = response.text
    assert PLOTLY_JS in html
    assert 'id="classification-form"' in html
    assert "/static/js/classification-page.js" in html
    assert "How to read the confusion matrix and metrics" in html
    assert "Sensitivity (Recall)" in html
    assert 'value="nested"' in html


def test_classification_page_is_excluded_from_openapi(client: TestClient) -> None:
    schema = client.get("/api/openapi.json").json()
    assert "/classification" not in schema["paths"]
    assert "/api/ml/algorithms" in schema["paths"]
    assert "/api/ml/classification/evaluations" in schema["paths"]
