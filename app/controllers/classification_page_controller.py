"""HTML shell controller for the client-side rendered classification page."""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.controllers.templating import PLOTLY_JS, templates

router = APIRouter(include_in_schema=False, tags=["classification page"])


@router.get("/classification", response_class=HTMLResponse)
def show_classification(request: Request) -> HTMLResponse:
    """Serve the classification page shell; JS loads algorithm specs and runs models."""
    return templates.TemplateResponse(
        request=request,
        name="classification.html",
        context={
            "active_page": "classification",
            "plotly_js": PLOTLY_JS,
        },
    )
