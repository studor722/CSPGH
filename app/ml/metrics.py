"""Binary confusion-matrix metrics with safe division."""

from collections.abc import Sequence
from dataclasses import dataclass

from sklearn.metrics import confusion_matrix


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
