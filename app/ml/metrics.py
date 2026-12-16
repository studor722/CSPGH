"""Binary confusion-matrix metrics with safe division."""

from collections.abc import Sequence
from dataclasses import dataclass

from sklearn.metrics import (
    confusion_matrix,
    mean_absolute_error,
    r2_score,
    root_mean_squared_error,
)

MIN_VALUES_FOR_R2 = 2


@dataclass(frozen=True, slots=True)
class BinaryMetrics:
    """Confusion matrix counts and derived classification metrics."""

    tp: int
    tn: int
    fp: int
    fn: int
    sensitivity: float | None
    specificity: float | None
    precision: float | None
    npv: float | None
    accuracy: float | None


def _ratio(numerator: int, denominator: int) -> float | None:
    if denominator == 0:
        return None
    return float(numerator / denominator)


def binary_metrics(y_true: Sequence[int], y_pred: Sequence[int]) -> BinaryMetrics:
    """Compute TP/TN/FP/FN and sensitivity, specificity, precision, NPV, accuracy."""
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    tp_i, tn_i, fp_i, fn_i = int(tp), int(tn), int(fp), int(fn)
    return BinaryMetrics(
        tp=tp_i,
        tn=tn_i,
        fp=fp_i,
        fn=fn_i,
        sensitivity=_ratio(tp_i, tp_i + fn_i),
        specificity=_ratio(tn_i, tn_i + fp_i),
        precision=_ratio(tp_i, tp_i + fp_i),
        npv=_ratio(tn_i, tn_i + fn_i),
        accuracy=_ratio(tp_i + tn_i, tp_i + tn_i + fp_i + fn_i),
    )


@dataclass(frozen=True, slots=True)
class RegressionMetrics:
    """Regression error and goodness-of-fit metrics."""

    mae: float
    rmse: float
    r2: float | None


def regression_metrics(
    y_true: Sequence[float], y_pred: Sequence[float]
) -> RegressionMetrics:
    """Compute MAE, RMSE, and R² (when at least MIN_VALUES_FOR_R2 targets exist)."""
    return RegressionMetrics(
        mae=float(mean_absolute_error(y_true, y_pred)),
        rmse=float(root_mean_squared_error(y_true, y_pred)),
        r2=(
            float(r2_score(y_true, y_pred))
            if len(y_true) >= MIN_VALUES_FOR_R2
            else None
        ),
    )
