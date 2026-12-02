"""REST API controller for statistical analyses."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.controllers.api import figures
from app.controllers.api.errors import domain_errors_as_http
from app.controllers.api.schemas import GroupComparisonResponse, RelationshipResponse
from app.dependencies import get_analysis_service
from app.domain import GroupComparisonQuery, RelationshipQuery
from app.services.analysis_service import (
    DEFAULT_FIRST_YEAR,
    DEFAULT_LAST_YEAR,
    AnalysisService,
)

router = APIRouter(prefix="/api/analysis", tags=["analysis"])

Service = Annotated[AnalysisService, Depends(get_analysis_service)]
Groups = Annotated[
    list[str] | None,
    Query(description="Group names to compare (omit to compare all eligible groups)"),
]


def _unique(values: list[str] | None) -> tuple[str, ...]:
    if not values:
        return ()
    return tuple(dict.fromkeys(v.strip() for v in values if v.strip()))


@router.get("/group-comparison")
def get_group_comparison(
    service: Service,
    indicator: str,
    group_by: str = "income_group",
    group: Groups = None,
    first_year: int = DEFAULT_FIRST_YEAR,
    last_year: int = DEFAULT_LAST_YEAR,
) -> GroupComparisonResponse:
    """Compare an indicator across income groups or regions using a rank-based test."""
    query = GroupComparisonQuery(
        indicator_code=indicator.strip(),
        group_by=group_by.strip(),
        groups=_unique(group),
        first_year=first_year,
        last_year=last_year,
    )
    with domain_errors_as_http():
        comparison = service.compare_groups(query)
    return GroupComparisonResponse.from_domain(comparison, figures.box_plot(comparison))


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
