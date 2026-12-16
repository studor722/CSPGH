"""REST API controller for machine learning algorithm metadata and evaluations."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.controllers.api.errors import domain_errors_as_http
from app.controllers.api.figures import forecast_chart, shap_figures
from app.controllers.api.schemas import (
    AlgorithmResponse,
    ClassificationRequestBody,
    ClassificationResponse,
    ForecastRequestBody,
    ForecastResponse,
)
from app.dependencies import get_classification_service, get_forecast_service
from app.ml.algorithms import ALGORITHMS
from app.ml.regressors import REGRESSORS
from app.services.classification_service import ClassificationService
from app.services.forecast_service import ForecastService

router = APIRouter(prefix="/api/ml", tags=["machine learning"])

Service = Annotated[ClassificationService, Depends(get_classification_service)]
ForecastSvc = Annotated[ForecastService, Depends(get_forecast_service)]


@router.get("/algorithms")
def list_algorithms() -> list[AlgorithmResponse]:
    """Return available classification algorithms and their parameter specifications."""
    return [AlgorithmResponse.from_algorithm(alg) for alg in ALGORITHMS]


@router.get("/regressors")
def list_regressors() -> list[AlgorithmResponse]:
    """Return available forecasting regressors and their parameter specifications."""
    return [AlgorithmResponse.from_algorithm(alg) for alg in REGRESSORS]


@router.post("/classification/evaluations")
def evaluate_classification(
    body: ClassificationRequestBody,
    service: Service,
) -> ClassificationResponse:
    """Evaluate a classification pipeline on country-level data without storing state."""
    with domain_errors_as_http():
        result = service.evaluate(body.to_domain())
    return ClassificationResponse.from_domain(result)


@router.post("/forecast/evaluations")
def evaluate_forecast(
    body: ForecastRequestBody,
    service: ForecastSvc,
) -> ForecastResponse:
    """Train a forecasting model on historical lags, evaluate on the last year, and predict next year."""
    with domain_errors_as_http():
        result = service.evaluate(body.to_domain())
    return ForecastResponse.from_domain(
        result,
        figure=forecast_chart(result),
        shap_pair=shap_figures(result),
    )
