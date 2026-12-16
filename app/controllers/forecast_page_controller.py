"""HTML shell controller for the client-side rendered forecast page."""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.controllers.templating import PLOTLY_JS, templates

router = APIRouter(include_in_schema=False, tags=["forecast page"])


@router.get("/forecast", response_class=HTMLResponse)
def show_forecast(request: Request) -> HTMLResponse:
    """Serve the forecast page shell; JS loads lookups, regressors, and predictions."""
    return templates.TemplateResponse(
        request=request,
        name="forecast.html",
        context={
            "active_page": "forecast",
            "plotly_js": PLOTLY_JS,
        },
    )
