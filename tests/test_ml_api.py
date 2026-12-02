"""API tests for /api/ml/algorithms and /api/ml/classification/evaluations."""

from fastapi.testclient import TestClient
import pytest

from app.dependencies import get_classification_service
from app.main import create_app
from app.services.classification_service import ClassificationService
from tests.synthetic_countries import SyntheticCountryRepository

ALGORITHMS_URL = "/api/ml/algorithms"
EVALUATIONS_URL = "/api/ml/classification/evaluations"


@pytest.fixture()
def ml_client() -> TestClient:
    service = ClassificationService(SyntheticCountryRepository())
    app = create_app()
    app.dependency_overrides[get_classification_service] = lambda: service
    return TestClient(app)


def test_list_algorithms_exposes_baseline_knn_and_svm(ml_client: TestClient) -> None:
    response = ml_client.get(ALGORITHMS_URL)
    assert response.status_code == 200
    body = response.json()

    keys = [alg["key"] for alg in body]
    assert keys == ["dummy", "knn", "svm"]
    knn = next(alg for alg in body if alg["key"] == "knn")
    assert [p["name"] for p in knn["parameters"]] == ["n_neighbors", "weights", "metric"]


def test_evaluate_minimal_request_uses_defaults(ml_client: TestClient) -> None:
    response = ml_client.post(EVALUATIONS_URL, json={"algorithm": "knn"})
    assert response.status_code == 200
    body = response.json()

    assert body["algorithm_key"] == "knn"
    assert body["parameters"] == {
        "n_neighbors": 5,
        "weights": "uniform",
        "metric": "euclidean",
    }
    assert body["n_total"] == 180
    assert body["n_evaluated"] == 36
    assert set(body["metrics"].keys()) == {
        "tp",
        "tn",
        "fp",
        "fn",
        "sensitivity",
        "specificity",
        "precision",
        "npv",
        "accuracy",
    }


@pytest.mark.parametrize(
    ("body", "status_code"),
    [
        ({"algorithm": "forest"}, 404),  # service: UnknownAlgorithmError
        ({"algorithm": "knn", "parameters": {"n_neighbors": 0}}, 422),  # service: ParameterSpec
        ({"algorithm": "knn", "test_size": 0.9}, 422),  # Pydantic range check
        ({"algorithm": "knn", "validation": "kfold"}, 422),  # Pydantic literal check
        ({"algorithm": "dummy", "validation": "nested"}, 422),  # service: no tunable param
    ],
)
def test_bad_requests_are_rejected(
    ml_client: TestClient, body: dict, status_code: int
) -> None:
    response = ml_client.post(EVALUATIONS_URL, json=body)
    assert response.status_code == status_code
