"""Unit tests for regression algorithms and regression metrics."""

import numpy as np
import pytest

from app.errors import InvalidQueryError, UnknownAlgorithmError
from app.ml.metrics import regression_metrics
from app.ml.regressors import LastValueRegressor, get_regressor


def test_last_value_regressor_returns_first_lag_column():
    X = np.array([[72.5, 72.0, 71.5], [80.1, 79.8, 79.4]])
    y = np.array([72.8, 80.3])

    model = LastValueRegressor().fit(X, y)
    preds = model.predict(X)

    assert np.allclose(preds, [72.5, 80.1])


def test_forest_regressor_spec_validates_bounds():
    forest = get_regressor("forest")
    assert forest.explainable is True
    assert get_regressor("naive").explainable is False

    parsed = forest.parse({"n_estimators": 50, "max_depth": 5, "min_samples_leaf": 2})
    assert parsed == {"n_estimators": 50, "max_depth": 5, "min_samples_leaf": 2}

    with pytest.raises(InvalidQueryError):
        forest.parse({"n_estimators": 5})

    with pytest.raises(UnknownAlgorithmError):
        get_regressor("missing_model")


def test_regression_metrics_computes_mae_rmse_and_r2():
    metrics = regression_metrics([10.0, 20.0, 30.0], [11.0, 19.0, 30.0])
    assert metrics.mae == pytest.approx(2.0 / 3.0)
    assert metrics.rmse == pytest.approx((2.0 / 3.0) ** 0.5)
    assert metrics.r2 is not None and metrics.r2 > 0.98

    single = regression_metrics([10.0], [10.5])
    assert single.mae == pytest.approx(0.5)
    assert single.r2 is None
