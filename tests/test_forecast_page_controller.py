"""Tests that the /forecast shell and its JavaScript modules are served without a DB."""

from fastapi.testclient import TestClient

from app.main import app


def test_forecast_shell_and_scripts_served_without_db():
    client = TestClient(app)

    page = client.get("/forecast")
    assert page.status_code == 200
    assert 'id="forecast-form"' in page.text
    assert 'id="forecast-chart"' in page.text
    assert 'id="forecast-explain"' in page.text
    assert 'id="forecast-shap-section"' in page.text

    for js_file in (
        "api-client.js",
        "parameters.js",
        "dom.js",
        "forecast-model.js",
        "forecast-view.js",
        "forecast-page.js",
    ):
        resp = client.get(f"/static/js/{js_file}")
        assert resp.status_code == 200
        assert len(resp.text) > 0
