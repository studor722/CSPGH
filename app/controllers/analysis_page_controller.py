"""HTML shell controller for the client-side rendered statistical analysis page."""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.controllers.templating import PLOTLY_JS, templates
from app.services.analysis_service import DEFAULT_FIRST_YEAR, DEFAULT_LAST_YEAR

router = APIRouter(include_in_schema=False, tags=["analysis page"])


@router.get("/analysis", response_class=HTMLResponse)
def show_analysis(request: Request) -> HTMLResponse:
    """Serve the analysis page shell; JavaScript fetches options and results from /api."""
    return templates.TemplateResponse(
        request=request,
        name="analysis.html",
        context={
            "active_page": "analysis",
            "plotly_js": PLOTLY_JS,
            "first_year": DEFAULT_FIRST_YEAR,
            "last_year": DEFAULT_LAST_YEAR,
        },
    )
