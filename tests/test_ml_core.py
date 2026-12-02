"""Unit tests for app/ml/algorithms.py and app/ml/metrics.py."""

import pytest

from app.errors import InvalidQueryError, UnknownAlgorithmError
from app.ml.algorithms import build_pipeline, get_algorithm
from app.ml.metrics import binary_metrics


def test_algorithm_parse_applies_defaults_and_rejects_invalid_values() -> None:
    knn = get_algorithm("knn")
    assert knn.parse(None) == {
        "n_neighbors": 5,
        "weights": "uniform",
        "metric": "euclidean",
    }
    assert knn.parse({"n_neighbors": 7, "weights": "distance"}) == {
        "n_neighbors": 7,
        "weights": "distance",
        "metric": "euclidean",
    }

    with pytest.raises(InvalidQueryError, match="between 1 and 50"):
        knn.parse({"n_neighbors": 0})

    with pytest.raises(InvalidQueryError, match="Unknown parameter"):
        knn.parse({"C": 1.0})

    with pytest.raises(UnknownAlgorithmError):
        get_algorithm("forest")


def test_svm_parameters_and_pipeline_steps() -> None:
    svm = get_algorithm("svm")
    params = svm.parse({"C": 2.5, "kernel": "linear"})
    assert params == {"C": 2.5, "kernel": "linear", "gamma": "scale"}

    scaled = build_pipeline(svm, params, imputer_strategy="median", scale=True)
    assert [name for name, _ in scaled.steps] == ["imputer", "scaler", "model"]

    unscaled = build_pipeline(svm, params, imputer_strategy="mean", scale=False)
    assert [name for name, _ in unscaled.steps] == ["imputer", "model"]


def test_binary_metrics_handles_normal_and_single_class_predictions() -> None:
    # 3 TP, 4 TN, 1 FP, 2 FN
    y_true = [1, 1, 1, 1, 1, 0, 0, 0, 0, 0]
    y_pred = [1, 1, 1, 0, 0, 1, 0, 0, 0, 0]
    m = binary_metrics(y_true, y_pred)

    assert (m.tp, m.tn, m.fp, m.fn) == (3, 4, 1, 2)
    assert m.sensitivity == pytest.approx(3 / 5)
    assert m.specificity == pytest.approx(4 / 5)
    assert m.precision == pytest.approx(3 / 4)
    assert m.npv == pytest.approx(4 / 6)
    assert m.accuracy == pytest.approx(7 / 10)

    # All-zero predictions (like a majority-0 baseline): precision divides by zero -> None
    all_zero = binary_metrics([1, 1, 0, 0, 0], [0, 0, 0, 0, 0])
    assert all_zero.sensitivity == 0.0
    assert all_zero.precision is None
    assert all_zero.specificity == 1.0
