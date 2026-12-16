"""Unit tests for ForecastService using 60 synthetic countries without a database."""

import numpy as np
import pytest
from sklearn.base import BaseEstimator, RegressorMixin

from app.domain import ForecastRequest
from app.errors import InvalidQueryError, UnknownIndicatorError
from app.ml.algorithms import Algorithm
from app.ml.regressors import REGRESSORS
from app.services.forecast_service import ForecastService
from tests.synthetic_years import (
    FIRST_COMPLETE_YEAR,
    GAP_COUNTRY,
    GAP_YEAR,
    LAGS,
    LAST_YEAR,
    N_COUNTRIES,
    ROWS_LOST_TO_THE_GAP,
    FakeYearlyRepository,
)


class RecordingRegressor(RegressorMixin, BaseEstimator):
    """Records training row counts for evaluation and final fits."""

    row_counts: list[int] = []

    def fit(self, X, y):  # noqa: N803
        RecordingRegressor.row_counts.append(len(X))
        self.mean_ = float(np.mean(y))
        return self

    def predict(self, X):  # noqa: N803
        return np.full(len(X), self.mean_, dtype=float)


def test_the_model_never_trains_on_the_year_it_forecasts():
    RecordingRegressor.row_counts = []
    recording = Algorithm(
        key="recording",
        label="Recording",
        description="Test helper",
        parameters=(),
        make=RecordingRegressor,
        explainable=False,
    )
    registry = {alg.key: alg for alg in REGRESSORS}
    registry["recording"] = recording
    service = ForecastService(FakeYearlyRepository(), regressors=registry)

    service.evaluate(
        ForecastRequest(
            indicator_code="OWID_LIFE_EXPECTANCY",
            country_iso3="C02",
            algorithm="recording",
            parameters={},
            lags=LAGS,
        )
    )

    def rows_up_to(year: int) -> int:
        return (
            N_COUNTRIES * (year - FIRST_COMPLETE_YEAR + 1) - ROWS_LOST_TO_THE_GAP
        )

    evaluated, final = RecordingRegressor.row_counts
    assert evaluated == rows_up_to(LAST_YEAR - 1)
    assert final == rows_up_to(LAST_YEAR)


def test_gap_year_is_never_filled_with_older_values_and_clamps_non_negative():
    service = ForecastService(FakeYearlyRepository())
    result = service.evaluate(
        ForecastRequest(
            indicator_code="OWID_LIFE_EXPECTANCY",
            country_iso3=GAP_COUNTRY,
            algorithm="forest",
            parameters={"n_estimators": 20, "max_depth": 5, "min_samples_leaf": 2},
            lags=LAGS,
        )
    )

    assert result.test_year == LAST_YEAR
    assert result.n_test == N_COUNTRIES
    assert result.next_year.year == LAST_YEAR + 1
    assert result.next_year.predicted >= 0.0
    assert result.next_year.naive >= 0.0
    # GAP_YEAR should not appear in history for GAP_COUNTRY.
    assert all(pt.year != GAP_YEAR for pt in result.history)


def test_invalid_lags_and_unknown_indicator_rejected():
    service = ForecastService(FakeYearlyRepository())

    with pytest.raises(InvalidQueryError):
        service.evaluate(ForecastRequest(lags=0))

    with pytest.raises(UnknownIndicatorError):
        service.evaluate(ForecastRequest(indicator_code="DOES_NOT_EXIST"))


def test_shap_values_add_up_to_forecast_and_lag_1_matters_most():
    service = ForecastService(FakeYearlyRepository())
    result = service.evaluate(
        ForecastRequest(
            indicator_code="OWID_LIFE_EXPECTANCY",
            country_iso3="C02",
            algorithm="forest",
            parameters={"n_estimators": 30, "max_depth": 6, "min_samples_leaf": 2},
            lags=LAGS,
            explain=True,
        )
    )

    explanation = result.explanation
    assert explanation is not None
    total = explanation.base_value + sum(
        item.contribution for item in explanation.country
    )
    assert total == pytest.approx(result.next_year.predicted, abs=1e-4)
    assert explanation.importance[0].feature == "lag_1"


def test_shap_refused_for_naive_baseline():
    service = ForecastService(FakeYearlyRepository())
    with pytest.raises(InvalidQueryError):
        service.evaluate(
            ForecastRequest(
                indicator_code="OWID_LIFE_EXPECTANCY",
                country_iso3="C02",
                algorithm="naive",
                explain=True,
            )
        )
