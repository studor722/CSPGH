"""Server-side Plotly figure builders for the presentation/API layer."""

from collections import defaultdict
from typing import Any

import plotly.graph_objects as go

from app.domain import (
    ForecastResult,
    GroupComparisonResult,
    IndicatorInfo,
    RelationshipResult,
)

_BASE_LAYOUT: dict[str, Any] = {
    "paper_bgcolor": "rgba(0,0,0,0)",
    "plot_bgcolor": "rgba(15, 23, 42, 0.35)",
    "font": {"color": "#e2e8f0", "family": "system-ui, -apple-system, sans-serif"},
    "margin": {"l": 60, "r": 24, "t": 24, "b": 70},
    "legend": {"orientation": "h", "y": -0.22, "x": 0},
}


def _axis_label(indicator: IndicatorInfo, is_log10: bool) -> str:
    base = indicator.name
    if indicator.unit:
        base = f"{base} ({indicator.unit})"
    return f"log10 {base}" if is_log10 else base


def scatter_with_line(result: RelationshipResult) -> dict[str, Any]:
    """Build a Plotly scatter chart colored by region with the simple OLS fit line."""
    by_region: dict[str, list[tuple[str, float, float]]] = defaultdict(list)
    for point in result.points:
        by_region[point.region].append((point.country_name, point.x, point.y))

    fig = go.Figure()
    for region in sorted(by_region):
        entries = by_region[region]
        fig.add_trace(
            go.Scatter(
                x=[e[1] for e in entries],
                y=[e[2] for e in entries],
                text=[e[0] for e in entries],
                mode="markers",
                name=region,
                marker={"size": 7, "opacity": 0.85},
                hovertemplate=(
                    "<b>%{text}</b><br>"
                    "x: %{x:.3f}<br>"
                    "y: %{y:.3f}<extra>%{fullData.name}</extra>"
                ),
            )
        )

    xs = [p.x for p in result.points]
    x_min, x_max = min(xs), max(xs)
    sign = "+" if result.slope.value >= 0 else "-"
    fig.add_trace(
        go.Scatter(
            x=[x_min, x_max],
            y=[
                result.intercept + result.slope.value * x_min,
                result.intercept + result.slope.value * x_max,
            ],
            mode="lines",
            name=f"OLS: y = {result.intercept:.2f} {sign} {abs(result.slope.value):.2f}x",
            line={"color": "#94a3b8", "width": 2, "dash": "dash"},
            hoverinfo="skip",
        )
    )

    fig.update_layout(
        **_BASE_LAYOUT,
        xaxis={
            "title": _axis_label(result.x_indicator, result.x_log10),
            "gridcolor": "rgba(148, 163, 184, 0.15)",
            "zerolinecolor": "rgba(148, 163, 184, 0.25)",
        },
        yaxis={
            "title": _axis_label(result.y_indicator, result.y_log10),
            "gridcolor": "rgba(148, 163, 184, 0.15)",
            "zerolinecolor": "rgba(148, 163, 184, 0.25)",
        },
        height=440,
    )
    return fig.to_dict()


def box_plot(comparison: GroupComparisonResult) -> dict[str, Any]:
    """Build a Plotly box plot with one trace per group and every country shown as a point."""
    fig = go.Figure()
    for summary in comparison.groups:
        fig.add_trace(
            go.Box(
                y=[p.value for p in summary.points],
                text=[p.country_name for p in summary.points],
                name=summary.group,
                boxpoints="all",
                jitter=0.35,
                pointpos=0,
                boxmean=True,
                marker={"size": 5, "opacity": 0.75},
                hovertemplate="<b>%{text}</b><br>%{y:.2f}<extra>%{fullData.name}</extra>",
            )
        )

    fig.update_layout(
        **_BASE_LAYOUT,
        showlegend=False,
        xaxis={
            "gridcolor": "rgba(148, 163, 184, 0.15)",
        },
        yaxis={
            "title": _axis_label(comparison.indicator, False),
            "gridcolor": "rgba(148, 163, 184, 0.15)",
            "zerolinecolor": "rgba(148, 163, 184, 0.25)",
        },
        height=440,
    )
    return fig.to_dict()


def forecast_chart(result: ForecastResult) -> dict[str, Any]:
    """Build a Plotly time-series chart showing history, test-year prediction, and next year."""
    fig = go.Figure()
    hist_years = [pt.year for pt in result.history]
    hist_values = [pt.value for pt in result.history]

    fig.add_trace(
        go.Scatter(
            x=hist_years,
            y=hist_values,
            mode="lines+markers",
            name=f"{result.country_name} (observed)",
            line={"color": "#0a84ff", "width": 2.5},
            marker={"size": 6},
            hovertemplate="Year %{x}: %{y:.2f}<extra>Observed</extra>",
        )
    )

    if result.test_predicted is not None:
        fig.add_trace(
            go.Scatter(
                x=[result.test_year],
                y=[result.test_predicted],
                mode="markers",
                name=f"Test forecast ({result.test_year})",
                marker={"color": "#ff9f0a", "size": 10, "symbol": "diamond"},
                hovertemplate="Test %{x}: %{y:.2f}<extra>Model test</extra>",
            )
        )

    last_year = hist_years[-1]
    last_val = hist_values[-1]
    fig.add_trace(
        go.Scatter(
            x=[last_year, result.next_year.year],
            y=[last_val, result.next_year.predicted],
            mode="lines+markers",
            name=f"{result.algorithm_label} ({result.next_year.year})",
            line={"color": "#30d158", "width": 2.5, "dash": "dash"},
            marker={"size": 10, "symbol": "star"},
            hovertemplate="Forecast %{x}: %{y:.2f}<extra>Model</extra>",
        )
    )

    if result.algorithm_key != "naive":
        fig.add_trace(
            go.Scatter(
                x=[last_year, result.next_year.year],
                y=[last_val, result.next_year.naive],
                mode="lines+markers",
                name=f"Naive ({result.next_year.year})",
                line={"color": "#94a3b8", "width": 2, "dash": "dot"},
                marker={"size": 8},
                hovertemplate="Naive %{x}: %{y:.2f}<extra>Naive</extra>",
            )
        )

    fig.update_layout(
        **_BASE_LAYOUT,
        xaxis={
            "title": "Year",
            "dtick": 2,
            "gridcolor": "rgba(148, 163, 184, 0.15)",
        },
        yaxis={
            "title": _axis_label(result.indicator, False),
            "gridcolor": "rgba(148, 163, 184, 0.15)",
            "zerolinecolor": "rgba(148, 163, 184, 0.25)",
        },
        height=420,
    )
    return fig.to_dict()


def shap_figures(result: ForecastResult) -> tuple[dict[str, Any], dict[str, Any]] | None:
    """Build Plotly global importance and single-country waterfall figures from SHAP values."""
    explanation = result.explanation
    if explanation is None:
        return None

    ordered_imp = list(reversed(explanation.importance))
    imp_fig = go.Figure(
        go.Bar(
            x=[item.importance for item in ordered_imp],
            y=[item.label for item in ordered_imp],
            orientation="h",
            marker={"color": "#0a84ff"},
            hovertemplate="%{y}: %{x:.3f}<extra>Mean |SHAP|</extra>",
        )
    )
    imp_fig.update_layout(
        **_BASE_LAYOUT,
        showlegend=False,
        xaxis={
            "title": f"Mean |SHAP value| ({result.indicator.unit or 'units'})",
            "gridcolor": "rgba(148, 163, 184, 0.15)",
        },
        yaxis={"automargin": True},
        height=280,
    )

    labels = ["Base value", *[f"{item.label} ({item.value:.2f})" for item in explanation.country], "Forecast"]
    measures = ["absolute", *["relative" for _ in explanation.country], "total"]
    values = [
        explanation.base_value,
        *[item.contribution for item in explanation.country],
        result.next_year.predicted,
    ]
    wf_fig = go.Figure(
        go.Waterfall(
            x=labels,
            y=values,
            measure=measures,
            increasing={"marker": {"color": "#30d158"}},
            decreasing={"marker": {"color": "#ff453a"}},
            totals={"marker": {"color": "#0a84ff"}},
            connector={"line": {"color": "rgba(148, 163, 184, 0.4)"}},
            hovertemplate="%{x}: %{y:.3f}<extra></extra>",
        )
    )
    wf_fig.update_layout(
        **_BASE_LAYOUT,
        showlegend=False,
        xaxis={"automargin": True},
        yaxis={
            "title": _axis_label(result.indicator, False),
            "gridcolor": "rgba(148, 163, 184, 0.15)",
        },
        height=320,
    )
    return imp_fig.to_dict(), wf_fig.to_dict()
