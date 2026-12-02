"""Pydantic Data Transfer Objects (DTOs) defining the public REST API contract."""

from decimal import Decimal
from typing import Any

from pydantic import BaseModel

from app.domain import (
    CountrySeries,
    CountrySummary,
    GroupComparisonResult,
    GroupSummary,
    IndicatorInfo,
    IndicatorSummary,
    Period,
    PeriodAverageReport,
    RelationshipResult,
    SlopeEstimate,
    StatisticalTest,
)


def _to_number(value: Decimal | None) -> float | None:
    return float(value) if value is not None else None


class CountryResponse(BaseModel):
    """Public country representation for lookup endpoints."""

    iso3: str
    name: str

    @classmethod
    def from_domain(cls, country: CountrySummary) -> "CountryResponse":
        return cls(iso3=country.iso3, name=country.name)


class IndicatorResponse(BaseModel):
    """Public indicator summary for lookup endpoints."""

    code: str
    name: str

    @classmethod
    def from_domain(cls, indicator: IndicatorSummary) -> "IndicatorResponse":
        return cls(code=indicator.code, name=indicator.name)


class IndicatorDetailResponse(BaseModel):
    """Detailed indicator metadata including measurement unit."""

    code: str
    name: str
    unit: str

    @classmethod
    def from_domain(cls, indicator: IndicatorInfo) -> "IndicatorDetailResponse":
        return cls(code=indicator.code, name=indicator.name, unit=indicator.unit)


class PeriodResponse(BaseModel):
    """Year bucket metadata used as chart x-axis and table columns."""

    start: int
    end: int
    label: str

    @classmethod
    def from_domain(cls, period: Period) -> "PeriodResponse":
        return cls(start=period.start, end=period.end, label=period.label)


class CountrySeriesResponse(BaseModel):
    """One country's ordered per-period averages."""

    country_iso3: str
    country_name: str
    averages: list[float | None]

    @classmethod
    def from_domain(cls, series: CountrySeries) -> "CountrySeriesResponse":
        return cls(
            country_iso3=series.country_iso3,
            country_name=series.country_name,
            averages=[_to_number(a) for a in series.averages],
        )


class PeriodAveragesResponse(BaseModel):
    """Top-level response payload for /api/indicators/{code}/period-averages."""

    indicator: IndicatorDetailResponse
    periods: list[PeriodResponse]
    series: list[CountrySeriesResponse]

    @classmethod
    def from_domain(cls, report: PeriodAverageReport) -> "PeriodAveragesResponse":
        return cls(
            indicator=IndicatorDetailResponse.from_domain(report.indicator),
            periods=[PeriodResponse.from_domain(p) for p in report.periods],
            series=[CountrySeriesResponse.from_domain(s) for s in report.series],
        )


class SlopeEstimateResponse(BaseModel):
    """OLS slope value paired with its 95% confidence interval."""

    value: float
    ci_low: float
    ci_high: float

    @classmethod
    def from_domain(cls, slope: SlopeEstimate) -> "SlopeEstimateResponse":
        return cls(value=slope.value, ci_low=slope.ci_low, ci_high=slope.ci_high)


class RelationshipResponse(BaseModel):
    """Response payload for /api/analysis/relationship."""

    x_indicator: IndicatorDetailResponse
    y_indicator: IndicatorDetailResponse
    control_indicator: IndicatorDetailResponse | None
    x_log10: bool
    y_log10: bool
    control_log10: bool
    first_year: int
    last_year: int
    n: int
    pearson_r: float
    pearson_p: float
    spearman_rho: float
    spearman_p: float
    slope: SlopeEstimateResponse
    intercept: float
    controlled_slope: SlopeEstimateResponse | None
    figure: dict[str, Any]

    @classmethod
    def from_domain(
        cls, result: RelationshipResult, figure: dict[str, Any]
    ) -> "RelationshipResponse":
        return cls(
            x_indicator=IndicatorDetailResponse.from_domain(result.x_indicator),
            y_indicator=IndicatorDetailResponse.from_domain(result.y_indicator),
            control_indicator=(
                IndicatorDetailResponse.from_domain(result.control_indicator)
                if result.control_indicator is not None
                else None
            ),
            x_log10=result.x_log10,
            y_log10=result.y_log10,
            control_log10=result.control_log10,
            first_year=result.first_year,
            last_year=result.last_year,
            n=result.n,
            pearson_r=result.pearson_r,
            pearson_p=result.pearson_p,
            spearman_rho=result.spearman_rho,
            spearman_p=result.spearman_p,
            slope=SlopeEstimateResponse.from_domain(result.slope),
            intercept=result.intercept,
            controlled_slope=(
                SlopeEstimateResponse.from_domain(result.controlled_slope)
                if result.controlled_slope is not None
                else None
            ),
            figure=figure,
        )


class StatisticalTestResponse(BaseModel):
    """Rank-based hypothesis test summary."""

    name: str
    statistic: float
    p_value: float

    @classmethod
    def from_domain(cls, test: StatisticalTest) -> "StatisticalTestResponse":
        return cls(name=test.name, statistic=test.statistic, p_value=test.p_value)


class GroupSummaryResponse(BaseModel):
    """Per-group country count, mean, and median."""

    group: str
    n: int
    mean: float
    median: float

    @classmethod
    def from_domain(cls, summary: GroupSummary) -> "GroupSummaryResponse":
        return cls(
            group=summary.group,
            n=summary.n,
            mean=summary.mean,
            median=summary.median,
        )


class GroupComparisonResponse(BaseModel):
    """Response payload for /api/analysis/group-comparison."""

    indicator: IndicatorDetailResponse
    group_by: str
    first_year: int
    last_year: int
    groups: list[GroupSummaryResponse]
    test: StatisticalTestResponse
    figure: dict[str, Any]

    @classmethod
    def from_domain(
        cls, result: GroupComparisonResult, figure: dict[str, Any]
    ) -> "GroupComparisonResponse":
        return cls(
            indicator=IndicatorDetailResponse.from_domain(result.indicator),
            group_by=result.group_by,
            first_year=result.first_year,
            last_year=result.last_year,
            groups=[GroupSummaryResponse.from_domain(g) for g in result.groups],
            test=StatisticalTestResponse.from_domain(result.test),
            figure=figure,
        )
