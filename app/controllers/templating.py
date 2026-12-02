"""Shared Jinja2 template configuration and matching Plotly.js CDN URL."""

from fastapi.templating import Jinja2Templates
from plotly.offline import get_plotlyjs_version

templates = Jinja2Templates(directory="app/templates")

# The plotly.js version that matches the installed Python package, so figures
# built on the server are always rendered by a compatible library.
PLOTLY_JS = f"https://cdn.plot.ly/plotly-{get_plotlyjs_version()}.min.js"
