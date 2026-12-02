"""REST API controller for statistical analyses."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.controllers.api import figures
from app.controllers.api.errors import domain_errors_as_http
from app.controllers.api.schemas import RelationshipResponse
from app.dependencies import get_analysis_service
from app.domain import RelationshipQuery
from app.services.analysis_service import (
    DEFAULT_FIRST_YEAR,
    DEFAULT_LAST_YEAR,
    AnalysisService,
)

router = APIRouter(prefix="/api/analysis", tags=["analysis"])

Service = Annotated[AnalysisService, Depends(get_analysis_service)]


@router.get("/relationship")
def get_relationship(
    service: Service,
    x: str,
    y: str,
    control: str | None = None,
    first_year: int = DEFAULT_FIRST_YEAR,
    last_year: int = DEFAULT_LAST_YEAR,
) -> RelationshipResponse:
    """Measure Pearson/Spearman correlation and simple/controlled OLS slopes for x vs y."""
    cleaned_control = control.strip() if control and control.strip() else None
    query = RelationshipQuery(
        x_code=x.strip(),
        y_code=y.strip(),
        first_year=first_year,
        last_year=last_year,
        control_code=cleaned_control,
    )
    with domain_errors_as_http():
        result = service.relationship(query)
    return RelationshipResponse.from_domain(result, figures.scatter_with_line(result))
