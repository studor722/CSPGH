"""Unit tests for ClassificationService using ~180 synthetic countries."""

import pytest

from app.domain import ClassificationRequest
from app.errors import InvalidQueryError, UnknownAlgorithmError
from app.services.classification_service import ClassificationService
from tests.synthetic_countries import SyntheticCountryRepository


@pytest.fixture()
def service() -> ClassificationService:
    return ClassificationService(SyntheticCountryRepository())


def _evaluate(
    service: ClassificationService,
    *,
    algorithm: str = "knn",
    parameters: dict | None = None,
    validation: str = "holdout",
    scale: bool = True,
    threshold: float = 4.0,
):
    return service.evaluate(
        ClassificationRequest(
            algorithm=algorithm,
            parameters=parameters or {},
            validation=validation,
            scale=scale,
            threshold=threshold,
        )
    )


def test_knn_and_svm_beat_baseline_on_leave_one_out(service: ClassificationService) -> None:
    baseline = _evaluate(service, algorithm="dummy", validation="loo")
    knn = _evaluate(service, algorithm="knn", validation="loo")
    svm = _evaluate(service, algorithm="svm", validation="loo")

    # Baseline predicts the larger class (0): finds no positive countries.
    assert baseline.sensitivity == 0.0
    assert baseline.precision is None
    assert baseline.n_evaluated == baseline.n_total == 180

    assert knn.accuracy is not None and baseline.accuracy is not None
    assert knn.accuracy > baseline.accuracy + 0.1
    assert svm.accuracy is not None
    assert svm.accuracy > baseline.accuracy + 0.1


def test_holdout_evaluates_test_split_and_lists_misclassified(
    service: ClassificationService,
) -> None:
    result = _evaluate(service, algorithm="knn", validation="holdout")
    assert result.n_total == 180
    assert result.n_evaluated == 36
    assert len(result.misclassified) == result.fp + result.fn


def test_classification_service_rejects_bad_requests(
    service: ClassificationService,
) -> None:
    with pytest.raises(UnknownAlgorithmError):
        _evaluate(service, algorithm="unknown_model")

    with pytest.raises(InvalidQueryError):
        _evaluate(service, algorithm="knn", parameters={"n_neighbors": 0})

    with pytest.raises(InvalidQueryError):
        _evaluate(service, algorithm="knn", validation="kfold")

    with pytest.raises(InvalidQueryError, match="only one class"):
        _evaluate(service, algorithm="knn", threshold=50.0)


def test_nested_cv_tunes_knn_and_rejects_baseline(service: ClassificationService) -> None:
    result = service.evaluate(
        ClassificationRequest(
            algorithm="knn",
            parameters={},
            validation="nested",
            inner_folds=3,
            scoring="balanced_accuracy",
            tuning_values=(1, 3, 5, 7),
        )
    )
    assert result.n_evaluated == 180
    assert result.best_parameters is not None
    assert result.best_parameters["n_neighbors"] in (1, 3, 5, 7)
    assert result.accuracy is not None and result.accuracy > 0.7

    with pytest.raises(InvalidQueryError, match="no tunable parameter"):
        _evaluate(service, algorithm="dummy", validation="nested")
