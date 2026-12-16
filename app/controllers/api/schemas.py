"""Pydantic Data Transfer Objects (DTOs) defining the public REST API contract."""

from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.domain import (
    ClassificationRequest,
    ClassificationResult,
    CountrySeries,
    CountrySummary,
    FeatureContribution,
    FeatureImportance,
    ForecastExplanation,
    ForecastRequest,
    ForecastResult,
    GroupComparisonResult,
    GroupSummary,
    IndicatorInfo,
    IndicatorSummary,
    MisclassifiedCountry,
    NextYearForecast,
    Period,
    PeriodAverageReport,
    RelationshipResult,
    SlopeEstimate,
    StatisticalTest,
)
from app.ml.algorithms import Algorithm, ParameterSpec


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


class ParameterSpecResponse(BaseModel):
    """Metadata describing one algorithm hyperparameter for dynamic UI controls."""

    name: str
    label: str
    kind: Literal["int", "float", "choice"]
    default: int | float | str
    help: str
    minimum: float | None = None
    maximum: float | None = None
    choices: list[str] = Field(default_factory=list)

    @classmethod
    def from_spec(cls, spec: ParameterSpec) -> "ParameterSpecResponse":
        return cls(
            name=spec.name,
            label=spec.label,
            kind=spec.kind,
            default=spec.default,
            help=spec.help,
            minimum=spec.minimum,
            maximum=spec.maximum,
            choices=list(spec.choices),
        )


class AlgorithmResponse(BaseModel):
    """Public metadata for one available classification algorithm."""

    key: str
    label: str
    description: str
    parameters: list[ParameterSpecResponse]
    tuned_parameter: str | None = None
    default_tuning_values: list[int | float | str] = Field(default_factory=list)
    explainable: bool = False

    @classmethod
    def from_algorithm(cls, algorithm: Algorithm) -> "AlgorithmResponse":
        return cls(
            key=algorithm.key,
            label=algorithm.label,
            description=algorithm.description,
            parameters=[ParameterSpecResponse.from_spec(p) for p in algorithm.parameters],
            tuned_parameter=algorithm.tuned_parameter,
            default_tuning_values=list(algorithm.default_tuning_values),
            explainable=algorithm.explainable,
        )


class ClassificationRequestBody(BaseModel):
    """JSON body accepted by POST /api/ml/classification/evaluations."""

    algorithm: str
    parameters: dict[str, int | float | str] = Field(default_factory=dict)
    threshold: float = Field(default=4.0, ge=-10.0, le=30.0)
    imputer_strategy: Literal["median", "mean"] = "median"
    scale: bool = True
    validation: Literal["holdout", "loo", "nested"] = "holdout"
    test_size: float = Field(default=0.2, ge=0.05, le=0.5)
    random_state: int = Field(default=42, ge=0, le=1_000_000)
    stratify: bool = True
    inner_folds: int = Field(default=5, ge=2, le=10)
    scoring: Literal["accuracy", "recall", "balanced_accuracy"] = "accuracy"
    tuning_values: list[int | float | str] = Field(default_factory=list)

    def to_domain(self) -> ClassificationRequest:
        return ClassificationRequest(
            algorithm=self.algorithm.strip(),
            parameters=dict(self.parameters),
            threshold=self.threshold,
            imputer_strategy=self.imputer_strategy,
            scale=self.scale,
            validation=self.validation,
            test_size=self.test_size,
            random_state=self.random_state,
            stratify=self.stratify,
            inner_folds=self.inner_folds,
            scoring=self.scoring,
            tuning_values=tuple(self.tuning_values),
        )


class MisclassifiedCountryResponse(BaseModel):
    """One misclassified country returned in an evaluation."""

    country_iso3: str
    country_name: str
    actual: int
    predicted: int

    @classmethod
    def from_domain(cls, item: MisclassifiedCountry) -> "MisclassifiedCountryResponse":
        return cls(
            country_iso3=item.country_iso3,
            country_name=item.country_name,
            actual=item.actual,
            predicted=item.predicted,
        )


class ClassificationMetricsResponse(BaseModel):
    """Confusion matrix counts and derived binary metrics."""

    tp: int
    tn: int
    fp: int
    fn: int
    sensitivity: float | None
    specificity: float | None
    precision: float | None
    npv: float | None
    accuracy: float | None


class ClassificationResponse(BaseModel):
    """Response payload for POST /api/ml/classification/evaluations."""

    algorithm_key: str
    algorithm_label: str
    parameters: dict[str, int | float | str]
    validation: str
    threshold: float
    imputer_strategy: str
    scale: bool
    feature_codes: list[str]
    n_total: int
    n_evaluated: int
    n_positive: int
    metrics: ClassificationMetricsResponse
    duration_ms: int
    misclassified: list[MisclassifiedCountryResponse]
    best_parameters: dict[str, int | float | str] | None = None

    @classmethod
    def from_domain(cls, result: ClassificationResult) -> "ClassificationResponse":
        return cls(
            algorithm_key=result.algorithm_key,
            algorithm_label=result.algorithm_label,
            parameters=dict(result.parameters),
            validation=result.validation,
            threshold=result.threshold,
            imputer_strategy=result.imputer_strategy,
            scale=result.scale,
            feature_codes=list(result.feature_codes),
            n_total=result.n_total,
            n_evaluated=result.n_evaluated,
            n_positive=result.n_positive,
            metrics=ClassificationMetricsResponse(
                tp=result.tp,
                tn=result.tn,
                fp=result.fp,
                fn=result.fn,
                sensitivity=result.sensitivity,
                specificity=result.specificity,
                precision=result.precision,
                npv=result.npv,
                accuracy=result.accuracy,
            ),
            duration_ms=result.duration_ms,
            misclassified=[
                MisclassifiedCountryResponse.from_domain(m) for m in result.misclassified
            ],
            best_parameters=(
                dict(result.best_parameters) if result.best_parameters is not None else None
            ),
        )


class ForecastRequestBody(BaseModel):
    """JSON body accepted by POST /api/ml/forecast/evaluations."""

    indicator_code: str = "OWID_LIFE_EXPECTANCY"
    country_iso3: str = "ROU"
    algorithm: str = "forest"
    parameters: dict[str, int | float | str] = Field(default_factory=dict)
    lags: int = Field(default=3, ge=1, le=5)
    explain: bool = False

    def to_domain(self) -> ForecastRequest:
        return ForecastRequest(
            indicator_code=self.indicator_code,
            country_iso3=self.country_iso3,
            algorithm=self.algorithm,
            parameters=dict(self.parameters),
            lags=self.lags,
            explain=self.explain,
        )


class RegressionMetricsResponse(BaseModel):
    """MAE, RMSE, and R² for one forecasting model."""

    mae: float
    rmse: float
    r2: float | None


class NextYearForecastResponse(BaseModel):
    """Next-year point prediction next to the naive baseline."""

    year: int
    predicted: float
    naive: float

    @classmethod
    def from_domain(cls, item: NextYearForecast) -> "NextYearForecastResponse":
        return cls(year=item.year, predicted=item.predicted, naive=item.naive)


class FeatureImportanceResponse(BaseModel):
    """Mean absolute SHAP value for one feature."""

    feature: str
    label: str
    importance: float

    @classmethod
    def from_domain(cls, item: FeatureImportance) -> "FeatureImportanceResponse":
        return cls(feature=item.feature, label=item.label, importance=item.importance)


class FeatureContributionResponse(BaseModel):
    """One feature's value and SHAP contribution for the selected country."""

    feature: str
    label: str
    value: float
    contribution: float

    @classmethod
    def from_domain(cls, item: FeatureContribution) -> "FeatureContributionResponse":
        return cls(
            feature=item.feature,
            label=item.label,
            value=item.value,
            contribution=item.contribution,
        )


class ForecastExplanationResponse(BaseModel):
    """SHAP global importance and country waterfall figures."""

    base_value: float
    importance: list[FeatureImportanceResponse]
    country: list[FeatureContributionResponse]
    importance_figure: dict[str, Any]
    waterfall_figure: dict[str, Any]

    @classmethod
    def from_domain(
        cls,
        explanation: ForecastExplanation,
        *,
        importance_figure: dict[str, Any],
        waterfall_figure: dict[str, Any],
    ) -> "ForecastExplanationResponse":
        return cls(
            base_value=explanation.base_value,
            importance=[
                FeatureImportanceResponse.from_domain(i) for i in explanation.importance
            ],
            country=[
                FeatureContributionResponse.from_domain(c) for c in explanation.country
            ],
            importance_figure=importance_figure,
            waterfall_figure=waterfall_figure,
        )


class ForecastResponse(BaseModel):
    """Response payload for POST /api/ml/forecast/evaluations."""

    indicator: IndicatorDetailResponse
    country_iso3: str
    country_name: str
    algorithm_key: str
    algorithm_label: str
    parameters: dict[str, int | float | str]
    lags: int
    test_year: int
    n_train: int
    n_test: int
    model_metrics: RegressionMetricsResponse
    naive_metrics: RegressionMetricsResponse
    next_year: NextYearForecastResponse
    test_actual: float | None
    test_predicted: float | None
    duration_ms: int
    figure: dict[str, Any]
    explanation: ForecastExplanationResponse | None = None

    @classmethod
    def from_domain(
        cls,
        result: ForecastResult,
        *,
        figure: dict[str, Any],
        shap_pair: tuple[dict[str, Any], dict[str, Any]] | None = None,
    ) -> "ForecastResponse":
        explanation_dto = None
        if result.explanation is not None and shap_pair is not None:
            explanation_dto = ForecastExplanationResponse.from_domain(
                result.explanation,
                importance_figure=shap_pair[0],
                waterfall_figure=shap_pair[1],
            )
        return cls(
            indicator=IndicatorDetailResponse.from_domain(result.indicator),
            country_iso3=result.country_iso3,
            country_name=result.country_name,
            algorithm_key=result.algorithm_key,
            algorithm_label=result.algorithm_label,
            parameters=dict(result.parameters),
            lags=result.lags,
            test_year=result.test_year,
            n_train=result.n_train,
            n_test=result.n_test,
            model_metrics=RegressionMetricsResponse(
                mae=result.model_mae,
                rmse=result.model_rmse,
                r2=result.model_r2,
            ),
            naive_metrics=RegressionMetricsResponse(
                mae=result.naive_mae,
                rmse=result.naive_rmse,
                r2=result.naive_r2,
            ),
            next_year=NextYearForecastResponse.from_domain(result.next_year),
            test_actual=result.test_actual,
            test_predicted=result.test_predicted,
            duration_ms=result.duration_ms,
            figure=figure,
            explanation=explanation_dto,
        )
