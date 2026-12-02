"""REST API controller for machine learning algorithm metadata and evaluations."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.controllers.api.errors import domain_errors_as_http
from app.controllers.api.schemas import (
    AlgorithmResponse,
    ClassificationRequestBody,
    ClassificationResponse,
)
from app.dependencies import get_classification_service
from app.ml.algorithms import ALGORITHMS
from app.services.classification_service import ClassificationService

router = APIRouter(prefix="/api/ml", tags=["machine learning"])

Service = Annotated[ClassificationService, Depends(get_classification_service)]


@router.get("/algorithms")
def list_algorithms() -> list[AlgorithmResponse]:
    """Return available classification algorithms and their parameter specifications."""
    return [AlgorithmResponse.from_algorithm(alg) for alg in ALGORITHMS]


@router.post("/classification/evaluations")
def evaluate_classification(
    body: ClassificationRequestBody,
    service: Service,
) -> ClassificationResponse:
    """Evaluate a classification pipeline on country-level data without storing state."""
    with domain_errors_as_http():
        result = service.evaluate(body.to_domain())
    return ClassificationResponse.from_domain(result)
