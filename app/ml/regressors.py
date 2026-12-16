"""Regression algorithm registry and naive last-value baseline."""

from typing import Any

import numpy as np
from sklearn.base import BaseEstimator, RegressorMixin
from sklearn.ensemble import RandomForestRegressor

from app.errors import UnknownAlgorithmError
from app.ml.algorithms import Algorithm, ParameterSpec

LAST_VALUE_COLUMN = 0


class LastValueRegressor(RegressorMixin, BaseEstimator):
    """Naive baseline that forecasts next year's value as this year's value (lag_1)."""

    def fit(self, X, y):  # noqa: N803 - X is the standard scikit-learn feature matrix name
        self.n_features_in_ = np.asarray(X).shape[1]
        return self

    def predict(self, X):  # noqa: N803
        return np.asarray(X, dtype=float)[:, LAST_VALUE_COLUMN]


def _make_forest(
    *,
    n_estimators: int = 300,
    max_depth: int = 0,
    min_samples_leaf: int = 5,
) -> RandomForestRegressor:
    return RandomForestRegressor(
        n_estimators=n_estimators,
        max_depth=None if max_depth == 0 else max_depth,
        min_samples_leaf=min_samples_leaf,
        random_state=42,
        n_jobs=-1,
    )


def _make_naive() -> LastValueRegressor:
    return LastValueRegressor()


REGRESSORS: tuple[Algorithm, ...] = (
    Algorithm(
        key="naive",
        label="Naive (last year)",
        description="Predicts next year equals this year; any learned model must beat it.",
        parameters=(),
        make=_make_naive,
        explainable=False,
    ),
    Algorithm(
        key="forest",
        label="Random forest",
        description="Averages many decision trees trained on random samples of past years.",
        parameters=(
            ParameterSpec(
                name="n_estimators",
                label="Trees",
                kind="int",
                default=300,
                minimum=10,
                maximum=1000,
                help="more trees: a more stable average, never overfitting; only slower",
            ),
            ParameterSpec(
                name="max_depth",
                label="Maximum depth (0 = no limit)",
                kind="int",
                default=0,
                minimum=0,
                maximum=30,
                help="deep trees learn details and can overfit",
            ),
            ParameterSpec(
                name="min_samples_leaf",
                label="Rows per leaf",
                kind="int",
                default=5,
                minimum=1,
                maximum=50,
                help="larger values give smoother forecasts by averaging more rows per leaf",
            ),
        ),
        make=_make_forest,
        explainable=True,
    ),
)

_REGRESSORS_BY_KEY: dict[str, Algorithm] = {alg.key: alg for alg in REGRESSORS}


def get_regressor(key: str) -> Algorithm:
    """Look up a regression Algorithm by key or raise UnknownAlgorithmError."""
    alg = _REGRESSORS_BY_KEY.get(key)
    if alg is None:
        raise UnknownAlgorithmError(f"Unknown regressor: {key!r}")
    return alg
