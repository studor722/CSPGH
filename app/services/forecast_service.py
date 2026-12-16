"""Service layer for leak-free time-ordered indicator forecasting."""

from collections.abc import Mapping
import time

import numpy as np
import pandas as pd
import shap
from sklearn.base import RegressorMixin

from app.domain import (
    CountryYearPoint,
    FeatureContribution,
    FeatureImportance,
    ForecastExplanation,
    ForecastRequest,
    ForecastResult,
    NextYearForecast,
    YearlyValue,
)
from app.errors import InvalidQueryError, UnknownIndicatorError
from app.ml.algorithms import Algorithm
from app.ml.metrics import regression_metrics
from app.ml.regressors import LastValueRegressor, REGRESSORS, get_regressor
from app.repositories.analysis_repository import AnalysisRepository

MIN_LAGS = 1
MAX_LAGS = 5
MIN_TRAINING_ROWS = 20
SHAP_SAMPLE_ROWS = 100
SHAP_RANDOM_STATE = 42
TARGET = "target"


def lag_name(k: int) -> str:
    """Return the DataFrame column name for the k-year lag."""
    return f"lag_{k}"


def lag_label(k: int) -> str:
    """Return a human-readable label for the k-year lag."""
    return "1 year ago" if k == 1 else f"{k} years ago"


def _forecast(model: RegressorMixin, X: pd.DataFrame) -> np.ndarray:  # noqa: N803
    # A rate or life expectancy cannot be negative.
    return np.maximum(0, model.predict(X))


def _build_lag_frames(
    values: list[YearlyValue], lags: int
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Build complete-case lag rows and per-country next-year forecast rows."""
    by_country: dict[str, list[YearlyValue]] = {}
    names: dict[str, str] = {}
    for item in values:
        by_country.setdefault(item.country_iso3, []).append(item)
        names[item.country_iso3] = item.country_name

    features = [lag_name(k) for k in range(1, lags + 1)]
    complete_parts: list[pd.DataFrame] = []
    next_parts: list[pd.DataFrame] = []

    for iso3, items in by_country.items():
        series = pd.Series(
            [it.value for it in items],
            index=[it.year for it in items],
            dtype=float,
        ).sort_index()
        years = range(int(series.index.min()), int(series.index.max()) + 2)
        reindexed = series.reindex(years)
        frame = pd.DataFrame(
            {
                "country_iso3": iso3,
                "country_name": names[iso3],
                "year": list(years),
                TARGET: reindexed.to_numpy(),
            }
        )
        for k in range(1, lags + 1):
            frame[lag_name(k)] = reindexed.shift(k).to_numpy()

        complete = frame.dropna(subset=[TARGET, *features])
        if not complete.empty:
            complete_parts.append(complete)

        next_year_val = int(series.index.max()) + 1
        next_candidate = frame[frame["year"] == next_year_val].dropna(subset=features)
        if not next_candidate.empty:
            next_parts.append(next_candidate)

    all_columns = ["country_iso3", "country_name", "year", TARGET, *features]
    rows = (
        pd.concat(complete_parts, ignore_index=True)
        if complete_parts
        else pd.DataFrame(columns=all_columns)
    )
    next_rows = (
        pd.concat(next_parts, ignore_index=True)
        if next_parts
        else pd.DataFrame(columns=all_columns)
    )
    return rows, next_rows


def _explain_forest(
    model: RegressorMixin,
    rows: pd.DataFrame,
    next_row: pd.DataFrame,
    lags: int,
) -> ForecastExplanation:
    """Compute global SHAP feature importance and single-country contributions."""
    features = [lag_name(k) for k in range(1, lags + 1)]
    explainer = shap.TreeExplainer(model)
    sample = rows[features].sample(
        min(SHAP_SAMPLE_ROWS, len(rows)),
        random_state=SHAP_RANDOM_STATE,
    )
    mean_absolute = np.abs(explainer.shap_values(sample)).mean(axis=0)
    contributions = explainer.shap_values(next_row[features])[0]
    base_value = float(np.asarray(explainer.expected_value).reshape(-1)[0])

    importance = tuple(
        sorted(
            (
                FeatureImportance(
                    feature=lag_name(k),
                    label=lag_label(k),
                    importance=float(mean_absolute[idx]),
                )
                for idx, k in enumerate(range(1, lags + 1))
            ),
            key=lambda item: item.importance,
            reverse=True,
        )
    )
    country = tuple(
        FeatureContribution(
            feature=lag_name(k),
            label=lag_label(k),
            value=float(next_row[lag_name(k)].iloc[0]),
            contribution=float(contributions[idx]),
        )
        for idx, k in enumerate(range(1, lags + 1))
    )
    return ForecastExplanation(
        base_value=base_value,
        importance=importance,
        country=country,
    )


class ForecastService:
    """Builds lag features without future leakage and compares against naive baseline."""

    def __init__(
        self,
        repository: AnalysisRepository,
        regressors: Mapping[str, Algorithm] | None = None,
    ) -> None:
        self._repository = repository
        self._regressors = (
            dict(regressors)
            if regressors is not None
            else {alg.key: alg for alg in REGRESSORS}
        )

    def _resolve_regressor(self, key: str) -> Algorithm:
        if key in self._regressors:
            return self._regressors[key]
        return get_regressor(key)

    def evaluate(self, request: ForecastRequest) -> ForecastResult:
        """Train on years before test_year, evaluate on test_year, and forecast next year."""
        started = time.perf_counter()

        if not (MIN_LAGS <= request.lags <= MAX_LAGS):
            raise InvalidQueryError(
                f"lags must be between {MIN_LAGS} and {MAX_LAGS} (got {request.lags})"
            )

        indicator = self._repository.find_indicator(request.indicator_code)
        if indicator is None:
            raise UnknownIndicatorError(
                f"unknown indicator {request.indicator_code!r}"
            )

        algorithm = self._resolve_regressor(request.algorithm)
        if request.explain and not algorithm.explainable:
            raise InvalidQueryError(
                f"{algorithm.label} does not support SHAP explanations"
            )
        parameters = algorithm.parse(request.parameters)

        yearly = self._repository.all_yearly_values(request.indicator_code)
        if not yearly:
            raise InvalidQueryError(
                f"no yearly observations found for indicator {request.indicator_code!r}"
            )

        rows, next_rows = _build_lag_frames(yearly, request.lags)
        if rows.empty:
            raise InvalidQueryError(
                f"not enough consecutive years to build {request.lags} lag(s)"
            )

        test_year = int(rows["year"].max())
        train = rows[rows["year"] < test_year]
        test = rows[rows["year"] == test_year]
        if len(train) < MIN_TRAINING_ROWS:
            raise InvalidQueryError(
                f"only {len(train)} rows to learn from before {test_year}; "
                f"at least {MIN_TRAINING_ROWS} are needed"
            )
        if test.empty:
            raise InvalidQueryError(f"no test rows available for {test_year}")

        clean_iso3 = request.country_iso3.strip().upper()
        country_history = sorted(
            (v for v in yearly if v.country_iso3 == clean_iso3),
            key=lambda v: v.year,
        )
        if not country_history:
            raise InvalidQueryError(
                f"no observations found for country {clean_iso3!r} on {request.indicator_code}"
            )

        next_row = next_rows[next_rows["country_iso3"] == clean_iso3]
        if next_row.empty:
            raise InvalidQueryError(
                f"{clean_iso3} is missing one of the last {request.lags} consecutive years "
                "needed to forecast next year"
            )

        features = [lag_name(k) for k in range(1, request.lags + 1)]
        model = algorithm.make(**parameters)
        model.fit(train[features], train[TARGET])
        predicted = _forecast(model, test[features])

        naive_model = LastValueRegressor()
        naive_model.fit(train[features], train[TARGET])
        naive_predicted = _forecast(naive_model, test[features])

        model_metrics = regression_metrics(test[TARGET].to_numpy(), predicted)
        naive_metrics = regression_metrics(test[TARGET].to_numpy(), naive_predicted)

        # Final model learns from every complete year to forecast next year.
        final_model = algorithm.make(**parameters)
        final_model.fit(rows[features], rows[TARGET])
        next_predicted = float(_forecast(final_model, next_row[features])[0])
        next_naive = float(_forecast(naive_model, next_row[features])[0])
        next_year_num = int(next_row["year"].iloc[0])

        explanation = (
            _explain_forest(final_model, rows, next_row, request.lags)
            if request.explain
            else None
        )

        test_country_mask = test["country_iso3"] == clean_iso3
        test_actual: float | None = None
        test_pred: float | None = None
        if bool(test_country_mask.any()):
            idx = int(test[test_country_mask].index[0])
            pos = list(test.index).index(idx)
            test_actual = float(test.loc[idx, TARGET])
            test_pred = float(predicted[pos])

        duration_ms = int((time.perf_counter() - started) * 1000)
        return ForecastResult(
            indicator=indicator,
            country_iso3=clean_iso3,
            country_name=country_history[0].country_name,
            algorithm_key=algorithm.key,
            algorithm_label=algorithm.label,
            parameters=parameters,
            lags=request.lags,
            test_year=test_year,
            n_train=len(train),
            n_test=len(test),
            model_mae=model_metrics.mae,
            model_rmse=model_metrics.rmse,
            model_r2=model_metrics.r2,
            naive_mae=naive_metrics.mae,
            naive_rmse=naive_metrics.rmse,
            naive_r2=naive_metrics.r2,
            next_year=NextYearForecast(
                year=next_year_num,
                predicted=next_predicted,
                naive=next_naive,
            ),
            history=tuple(
                CountryYearPoint(year=p.year, value=p.value)
                for p in country_history
            ),
            test_actual=test_actual,
            test_predicted=test_pred,
            duration_ms=duration_ms,
            explanation=explanation,
        )
