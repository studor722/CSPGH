"""Domain value objects shared across repository, service, and presentation layers."""

from dataclasses import dataclass, field
from decimal import Decimal

from app.models import Sex


@dataclass(frozen=True, slots=True)
class Option:
    """Selectable option rendered in HTML filter controls."""

    value: str
    label: str
    group: str | None = None


@dataclass(frozen=True, slots=True)
class FilterIssue:
    """Semantic conflict or mismatch detected in filter criteria."""

    message: str
    fix_param: str
    fix_label: str


@dataclass(frozen=True, slots=True)
class FilterOptions:
    """Dropdown options available for filtering warehouse observations."""

    countries: list[Option]
    indicators: list[Option]
    regions: list[Option]


@dataclass(frozen=True, slots=True)
class ObservationCriteria:
    """Filter criteria accepted when querying observations."""

    country_iso3: str | None = None
    indicator_code: str | None = None
    region: str | None = None
    year_from: int | None = None
    year_to: int | None = None
    sex: Sex | None = None
    is_outlier: bool | None = None

    @property
    def has_any_filter(self) -> bool:
        return any(
            value is not None
            for value in (
                self.country_iso3,
                self.indicator_code,
                self.region,
                self.year_from,
                self.year_to,
                self.sex,
                self.is_outlier,
            )
        )


@dataclass(frozen=True, slots=True)
class ObservationListItem:
    """Read-only observation row joined with country and indicator metadata."""

    observation_id: int
    country_name: str
    country_iso3: str
    region: str
    indicator_code: str
    indicator_name: str
    unit: str
    year: int
    sex: Sex
    value: Decimal | None
    is_outlier: bool


@dataclass(frozen=True, slots=True)
class YearBounds:
    """Year coverage summary for matching non-year filters."""

    min_year: int
    max_year: int
    total_count: int


@dataclass(frozen=True, slots=True)
class CountrySummary:
    """Read-only country metadata for selectors and JSON API responses."""

    iso3: str
    iso2: str | None
    name: str
    region: str | None
    income_group: str | None


@dataclass(frozen=True, slots=True)
class IndicatorSummary:
    """Read-only indicator metadata for JSON API responses."""

    indicator_id: int
    code: str
    name: str
    unit: str | None
    source_id: int


@dataclass(frozen=True, slots=True)
class CountryBaseline:
    """Country metadata paired with its latest baseline life expectancy."""

    iso3: str
    name: str
    region: str | None
    income_group: str | None
    life_expectancy: float
    reference_year: int


@dataclass(frozen=True, slots=True)
class GlobeCountryStat:
    """Latest baseline life expectancy snapshot used by the 3D globe."""

    iso3: str
    name: str
    region: str | None
    life_expectancy: float | None
    year: int


@dataclass(frozen=True, slots=True)
class IndicatorInfo:
    """Public indicator metadata used by period-average and indicator endpoints."""

    code: str
    name: str
    unit: str


@dataclass(frozen=True, slots=True)
class PeriodAverageQuery:
    """Validated query parameters for computing per-period country averages."""

    indicator_code: str
    country_iso3s: tuple[str, ...]
    first_year: int
    last_year: int
    period_years: int
    sex: Sex = Sex.BOTH


@dataclass(frozen=True, slots=True)
class Period:
    """A contiguous range of years [start, end] with a display label."""

    start: int
    end: int
    label: str


@dataclass(frozen=True, slots=True)
class PeriodAverage:
    """One aggregated country-period average row returned by the repository."""

    country_iso3: str
    country_name: str
    period_start: int
    average: Decimal | None
    observation_count: int = 0


@dataclass(frozen=True, slots=True)
class CountrySeries:
    """Ordered per-period averages for one country aligned to report periods."""

    country_iso3: str
    country_name: str
    averages: list[Decimal | None]


@dataclass(frozen=True, slots=True)
class PeriodAverageReport:
    """Complete per-period averages report for an indicator across countries."""

    indicator: IndicatorInfo
    periods: list[Period]
    series: list[CountrySeries]


@dataclass(frozen=True, slots=True)
class CountryValue:
    """Mean value of one indicator for one sovereign country over a year window."""

    country_iso3: str
    country_name: str
    region: str | None
    income_group: str | None
    indicator_code: str
    value: float


@dataclass(frozen=True, slots=True)
class SlopeEstimate:
    """OLS regression slope with its 95% confidence interval."""

    value: float
    ci_low: float
    ci_high: float


@dataclass(frozen=True, slots=True)
class RelationshipQuery:
    """Parameters for measuring the relationship between two indicators."""

    x_code: str
    y_code: str
    first_year: int
    last_year: int
    control_code: str | None = None


@dataclass(frozen=True, slots=True)
class RelationshipPoint:
    """One country plotted on the x/y relationship scatter chart."""

    country_iso3: str
    country_name: str
    region: str
    x: float
    y: float


@dataclass(frozen=True, slots=True)
class RelationshipResult:
    """Correlations, OLS slopes (simple and controlled), and points for x vs y."""

    x_indicator: IndicatorInfo
    y_indicator: IndicatorInfo
    control_indicator: IndicatorInfo | None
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
    slope: SlopeEstimate
    intercept: float
    controlled_slope: SlopeEstimate | None
    points: tuple[RelationshipPoint, ...]


@dataclass(frozen=True, slots=True)
class StatisticalTest:
    """Result of a statistical hypothesis test (name, test statistic, p-value)."""

    name: str
    statistic: float
    p_value: float


@dataclass(frozen=True, slots=True)
class GroupPoint:
    """One country value belonging to a group in a group-comparison chart."""

    country_iso3: str
    country_name: str
    value: float


@dataclass(frozen=True, slots=True)
class GroupSummary:
    """Summary statistics (n, mean, median) and country points for one group."""

    group: str
    n: int
    mean: float
    median: float
    points: tuple[GroupPoint, ...]


@dataclass(frozen=True, slots=True)
class GroupComparisonQuery:
    """Parameters for comparing an indicator across income groups or regions."""

    indicator_code: str
    group_by: str
    groups: tuple[str, ...]
    first_year: int
    last_year: int


@dataclass(frozen=True, slots=True)
class GroupComparisonResult:
    """Complete group-comparison result with per-group summaries and rank-based test."""

    indicator: IndicatorInfo
    group_by: str
    first_year: int
    last_year: int
    groups: tuple[GroupSummary, ...]
    test: StatisticalTest


@dataclass(frozen=True, slots=True)
class ClassificationRequest:
    """Validated settings for one country-level binary classification evaluation."""

    algorithm: str
    parameters: dict[str, int | float | str]
    threshold: float = 4.0
    imputer_strategy: str = "median"
    scale: bool = True
    validation: str = "holdout"
    test_size: float = 0.2
    random_state: int = 42
    stratify: bool = True
    inner_folds: int = 5
    scoring: str = "accuracy"
    tuning_values: tuple[int | float | str, ...] = ()


@dataclass(frozen=True, slots=True)
class MisclassifiedCountry:
    """A country whose predicted class disagreed with its observed outcome."""

    country_iso3: str
    country_name: str
    actual: int
    predicted: int


@dataclass(frozen=True, slots=True)
class ClassificationResult:
    """Complete outcome of one classification evaluation run."""

    algorithm_key: str
    algorithm_label: str
    parameters: dict[str, int | float | str]
    validation: str
    threshold: float
    imputer_strategy: str
    scale: bool
    feature_codes: tuple[str, ...]
    n_total: int
    n_evaluated: int
    n_positive: int
    tp: int
    tn: int
    fp: int
    fn: int
    sensitivity: float | None
    specificity: float | None
    precision: float | None
    npv: float | None
    accuracy: float | None
    duration_ms: int
    misclassified: tuple[MisclassifiedCountry, ...]
    best_parameters: dict[str, int | float | str] | None = None


@dataclass(frozen=True, slots=True)
class YearlyValue:
    """One country-year observation value used to build lag features."""

    country_iso3: str
    country_name: str
    year: int
    value: float


@dataclass(frozen=True, slots=True)
class ForecastRequest:
    """Validated settings for one next-year indicator forecasting run."""

    indicator_code: str = "OWID_LIFE_EXPECTANCY"
    country_iso3: str = "ROU"
    algorithm: str = "forest"
    parameters: dict[str, int | float | str] = field(default_factory=dict)
    lags: int = 3
    explain: bool = False


@dataclass(frozen=True, slots=True)
class CountryYearPoint:
    """One historical observation for the selected country."""

    year: int
    value: float


@dataclass(frozen=True, slots=True)
class NextYearForecast:
    """Predicted next-year value alongside the naive last-value forecast."""

    year: int
    predicted: float
    naive: float


@dataclass(frozen=True, slots=True)
class FeatureImportance:
    """Mean absolute SHAP contribution for one lag feature across a sample."""

    feature: str
    label: str
    importance: float


@dataclass(frozen=True, slots=True)
class FeatureContribution:
    """One feature's value and SHAP contribution for the selected country."""

    feature: str
    label: str
    value: float
    contribution: float


@dataclass(frozen=True, slots=True)
class ForecastExplanation:
    """SHAP global importance and single-country waterfall breakdown."""

    base_value: float
    importance: tuple[FeatureImportance, ...]
    country: tuple[FeatureContribution, ...]


@dataclass(frozen=True, slots=True)
class ForecastResult:
    """Complete outcome of one forecasting evaluation and next-year prediction."""

    indicator: IndicatorInfo
    country_iso3: str
    country_name: str
    algorithm_key: str
    algorithm_label: str
    parameters: dict[str, int | float | str]
    lags: int
    test_year: int
    n_train: int
    n_test: int
    model_mae: float
    model_rmse: float
    model_r2: float | None
    naive_mae: float
    naive_rmse: float
    naive_r2: float | None
    next_year: NextYearForecast
    history: tuple[CountryYearPoint, ...]
    test_actual: float | None
    test_predicted: float | None
    duration_ms: int
    explanation: ForecastExplanation | None = None


