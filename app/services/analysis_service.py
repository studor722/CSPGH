"""Statistical analysis service: relationships between indicators and confounding control."""

from collections import defaultdict
from collections.abc import Sequence
from statistics import mean, median
from typing import Protocol

import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats
from statsmodels.regression.linear_model import RegressionResultsWrapper

from app.domain import (
    CountryValue,
    GroupComparisonQuery,
    GroupComparisonResult,
    GroupPoint,
    GroupSummary,
    IndicatorInfo,
    RelationshipPoint,
    RelationshipQuery,
    RelationshipResult,
    SlopeEstimate,
    StatisticalTest,
)
from app.errors import InvalidQueryError, UnknownIndicatorError
from app.models import Sex
from app.services.analysis_table import LOG10_INDICATORS, analysis_table, log10

DEFAULT_FIRST_YEAR = 2015
DEFAULT_LAST_YEAR = 2019
MIN_COUNTRIES = 5
MIN_GROUP_SIZE = 3
MIN_GROUPS = 2
VALID_GROUP_BY = frozenset({"income_group", "region"})

_INCOME_GROUP_ORDER = {
    "High income": 0,
    "Upper middle income": 1,
    "Lower middle income": 2,
    "Low income": 3,
}


class AnalysisDataRepository(Protocol):
    """Repository interface consumed by AnalysisService."""

    def find_indicator(self, code: str) -> IndicatorInfo | None: ...

    def country_means(
        self,
        indicator_codes: Sequence[str],
        first_year: int,
        last_year: int,
        *,
        sex: Sex = Sex.BOTH,
    ) -> list[CountryValue]: ...


def _coefficient(fit: RegressionResultsWrapper, name: str) -> SlopeEstimate:
    ci_low, ci_high = fit.conf_int().loc[name]
    return SlopeEstimate(
        value=float(fit.params[name]),
        ci_low=float(ci_low),
        ci_high=float(ci_high),
    )


def _group_test(values_per_group: list[list[float]]) -> StatisticalTest:
    """Mann-Whitney U compares two groups; Kruskal-Wallis H, three or more."""
    if len(values_per_group) == 2:
        result = stats.mannwhitneyu(*values_per_group)
        name = "Mann-Whitney U"
    else:
        result = stats.kruskal(*values_per_group)
        name = "Kruskal-Wallis H"
    return StatisticalTest(
        name=name,
        statistic=float(result.statistic),
        p_value=float(result.pvalue),
    )


def _group_sort_key(group_by: str, name: str) -> tuple[int, str]:
    if group_by == "income_group":
        return (_INCOME_GROUP_ORDER.get(name, 99), name)
    return (0, name)


class AnalysisService:
    """Computes country-level statistical analyses over database indicators."""

    def __init__(self, repository: AnalysisDataRepository) -> None:
        self._repository = repository

    def _require_indicator(self, code: str) -> IndicatorInfo:
        info = self._repository.find_indicator(code)
        if info is None:
            raise UnknownIndicatorError(f"Unknown indicator: {code!r}")
        return info

    def relationship(self, query: RelationshipQuery) -> RelationshipResult:
        """Compute Pearson r, Spearman rho, and simple/controlled OLS slopes for x vs y."""
        if query.first_year > query.last_year:
            raise InvalidQueryError(
                f"first_year {query.first_year} is after last_year {query.last_year}"
            )
        if query.x_code == query.y_code:
            raise InvalidQueryError("x and y must be two different indicators")
        if query.control_code and query.control_code in (query.x_code, query.y_code):
            raise InvalidQueryError("control must be different from x and y")

        x_info = self._require_indicator(query.x_code)
        y_info = self._require_indicator(query.y_code)
        control_info = (
            self._require_indicator(query.control_code) if query.control_code else None
        )

        codes = [query.x_code, query.y_code]
        if query.control_code:
            codes.append(query.control_code)

        rows = self._repository.country_means(codes, query.first_year, query.last_year)
        wide = analysis_table(rows)

        missing_cols = [code for code in codes if code not in wide.columns]
        if missing_cols:
            raise InvalidQueryError(
                f"No observations in {query.first_year}-{query.last_year} for: {', '.join(missing_cols)}"
            )

        pairs = pd.DataFrame(index=wide.index)
        x_log10 = query.x_code in LOG10_INDICATORS
        y_log10 = query.y_code in LOG10_INDICATORS
        control_log10 = bool(query.control_code and query.control_code in LOG10_INDICATORS)

        pairs["x"] = log10(wide[query.x_code]) if x_log10 else wide[query.x_code]
        pairs["y"] = log10(wide[query.y_code]) if y_log10 else wide[query.y_code]
        if query.control_code:
            pairs["control"] = (
                log10(wide[query.control_code])
                if control_log10
                else wide[query.control_code]
            )

        pairs = pairs.dropna()
        if len(pairs) < MIN_COUNTRIES:
            raise InvalidQueryError(
                f"At least {MIN_COUNTRIES} countries with complete data are required (found {len(pairs)})"
            )
        if pairs["x"].nunique() < 2 or pairs["y"].nunique() < 2:
            raise InvalidQueryError(
                "x and y must each have at least two distinct values across countries"
            )

        pearson = stats.pearsonr(pairs["x"], pairs["y"])
        spearman = stats.spearmanr(pairs["x"], pairs["y"])
        simple_fit = smf.ols("y ~ x", data=pairs).fit()
        controlled_fit = (
            smf.ols("y ~ x + control", data=pairs).fit() if query.control_code else None
        )

        points = tuple(
            RelationshipPoint(
                country_iso3=str(iso3),
                country_name=str(name),
                region=str(region),
                x=float(row.x),
                y=float(row.y),
            )
            for (iso3, name, region, _income), row in pairs.iterrows()
        )

        return RelationshipResult(
            x_indicator=x_info,
            y_indicator=y_info,
            control_indicator=control_info,
            x_log10=x_log10,
            y_log10=y_log10,
            control_log10=control_log10,
            first_year=query.first_year,
            last_year=query.last_year,
            n=len(pairs),
            pearson_r=float(pearson.statistic),
            pearson_p=float(pearson.pvalue),
            spearman_rho=float(spearman.statistic),
            spearman_p=float(spearman.pvalue),
            slope=_coefficient(simple_fit, "x"),
            intercept=float(simple_fit.params["Intercept"]),
            controlled_slope=(
                _coefficient(controlled_fit, "x") if controlled_fit is not None else None
            ),
            points=points,
        )

    def compare_groups(self, query: GroupComparisonQuery) -> GroupComparisonResult:
        """Compare an indicator across income groups or regions using a rank-based test."""
        if query.first_year > query.last_year:
            raise InvalidQueryError(
                f"first_year {query.first_year} is after last_year {query.last_year}"
            )
        if query.group_by not in VALID_GROUP_BY:
            raise InvalidQueryError(
                f"group_by must be one of {sorted(VALID_GROUP_BY)}, got {query.group_by!r}"
            )
        if query.groups and len(query.groups) < MIN_GROUPS:
            raise InvalidQueryError(
                f"Select at least {MIN_GROUPS} groups to compare"
            )

        indicator = self._require_indicator(query.indicator_code)
        rows = self._repository.country_means(
            (query.indicator_code,), query.first_year, query.last_year
        )

        grouped: dict[str, list[GroupPoint]] = defaultdict(list)
        for row in rows:
            label = row.income_group if query.group_by == "income_group" else row.region
            if not label:
                continue
            grouped[label].append(
                GroupPoint(
                    country_iso3=row.country_iso3,
                    country_name=row.country_name,
                    value=row.value,
                )
            )

        if query.groups:
            selected_names = list(query.groups)
            for name in selected_names:
                if len(grouped.get(name, ())) < MIN_GROUP_SIZE:
                    raise InvalidQueryError(
                        f"Group {name!r} has fewer than {MIN_GROUP_SIZE} countries with data"
                    )
        else:
            selected_names = sorted(
                (name for name, pts in grouped.items() if len(pts) >= MIN_GROUP_SIZE),
                key=lambda name: _group_sort_key(query.group_by, name),
            )
            if len(selected_names) < MIN_GROUPS:
                raise InvalidQueryError(
                    f"At least {MIN_GROUPS} groups with {MIN_GROUP_SIZE}+ countries are required"
                )

        summaries: list[GroupSummary] = []
        values_per_group: list[list[float]] = []
        for name in selected_names:
            pts = tuple(grouped[name])
            vals = [p.value for p in pts]
            values_per_group.append(vals)
            summaries.append(
                GroupSummary(
                    group=name,
                    n=len(vals),
                    mean=float(mean(vals)),
                    median=float(median(vals)),
                    points=pts,
                )
            )

        test = _group_test(values_per_group)
        return GroupComparisonResult(
            indicator=indicator,
            group_by=query.group_by,
            first_year=query.first_year,
            last_year=query.last_year,
            groups=tuple(summaries),
            test=test,
        )
