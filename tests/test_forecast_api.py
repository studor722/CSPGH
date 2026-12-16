"""HTTP tests for /api/ml/regressors and /api/ml/forecast/evaluations."""

from fastapi.testclient import TestClient
import pytest

from app.dependencies import get_forecast_service
from app.services.forecast_service import ForecastService
from tests.synthetic_years import FakeYearlyRepository, LAST_YEAR


@pytest.fixture(autouse=True)
def _override_forecast_service(client: TestClient):
    client.app.dependency_overrides[get_forecast_service] = (
        lambda: ForecastService(FakeYearlyRepository())
    )
    yield
    client.app.dependency_overrides.pop(get_forecast_service, None)


def test_list_regressors_returns_naive_and_forest(client: TestClient):
    response = client.get("/api/ml/regressors")
    assert response.status_code == 200
    items = response.json()
    keys = [item["key"] for item in items]
    assert keys == ["naive", "forest"]
    assert items[0]["explainable"] is False
    assert items[1]["explainable"] is True


def test_evaluate_forecast_returns_metrics_next_year_and_figure(client: TestClient):
    response = client.post(
        "/api/ml/forecast/evaluations",
        json={
            "indicator_code": "OWID_LIFE_EXPECTANCY",
            "country_iso3": "C02",
            "algorithm": "forest",
            "parameters": {"n_estimators": 20, "max_depth": 6, "min_samples_leaf": 2},
            "lags": 3,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["indicator"]["code"] == "OWID_LIFE_EXPECTANCY"
    assert body["country_iso3"] == "C02"
    assert body["test_year"] == LAST_YEAR
    assert body["next_year"]["year"] == LAST_YEAR + 1
    assert "mae" in body["model_metrics"]
    assert "mae" in body["naive_metrics"]
    assert len(body["figure"]["data"]) >= 3


def test_evaluate_forecast_maps_domain_errors_to_http_codes(client: TestClient):
    missing_ind = client.post(
        "/api/ml/forecast/evaluations",
        json={"indicator_code": "UNKNOWN", "country_iso3": "C02"},
    )
    assert missing_ind.status_code == 404

    missing_alg = client.post(
        "/api/ml/forecast/evaluations",
        json={"indicator_code": "OWID_LIFE_EXPECTANCY", "country_iso3": "C02", "algorithm": "bad"},
    )
    assert missing_alg.status_code == 404

    bad_param = client.post(
        "/api/ml/forecast/evaluations",
        json={
            "indicator_code": "OWID_LIFE_EXPECTANCY",
            "country_iso3": "C02",
            "algorithm": "forest",
            "parameters": {"n_estimators": 1},
        },
    )
    assert bad_param.status_code == 422


def test_evaluate_forecast_with_shap_returns_explanation_and_rejects_naive(
    client: TestClient,
):
    ok_resp = client.post(
        "/api/ml/forecast/evaluations",
        json={
            "indicator_code": "OWID_LIFE_EXPECTANCY",
            "country_iso3": "C02",
            "algorithm": "forest",
            "parameters": {"n_estimators": 20, "max_depth": 5, "min_samples_leaf": 2},
            "lags": 3,
            "explain": True,
        },
    )
    assert ok_resp.status_code == 200
    exp = ok_resp.json()["explanation"]
    assert exp is not None
    assert len(exp["importance"]) == 3
    assert len(exp["country"]) == 3
    assert "data" in exp["importance_figure"]
    assert "data" in exp["waterfall_figure"]

    naive_resp = client.post(
        "/api/ml/forecast/evaluations",
        json={
            "indicator_code": "OWID_LIFE_EXPECTANCY",
            "country_iso3": "C02",
            "algorithm": "naive",
            "explain": True,
        },
    )
    assert naive_resp.status_code == 422
