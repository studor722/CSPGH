"""Service layer for leak-free country classification (baseline, KNN, SVM)."""

from collections.abc import Sequence
from dataclasses import dataclass
import time
from typing import Protocol

import pandas as pd
from sklearn.model_selection import (
    GridSearchCV,
    LeaveOneOut,
    StratifiedKFold,
    cross_val_predict,
    train_test_split,
)
from sklearn.pipeline import Pipeline

from app.domain import (
    ClassificationRequest,
    ClassificationResult,
    CountryValue,
    MisclassifiedCountry,
)
from app.errors import InvalidQueryError
from app.ml.algorithms import Algorithm, build_pipeline, get_algorithm
from app.ml.metrics import binary_metrics
from app.models import Sex
from app.services.analysis_table import LOG10_INDICATORS, analysis_table, log10

LIFE_EXPECTANCY_CODE = "WHOSIS_000001"
START_PERIOD = (2000, 2004)
END_PERIOD = (2015, 2019)
DEFAULT_FEATURES: tuple[str, ...] = (
    "M_Est_tob_curr_std",
    "SA_0000001400",
    "SH.XPD.CHEX.GD.ZS",
    "NY.GDP.PCAP.CD",
    "SP.DYN.IMRT.IN",
)
VALID_IMPUTERS = frozenset({"median", "mean"})
VALID_VALIDATIONS = frozenset({"holdout", "loo", "nested"})
VALID_SCORINGS = frozenset({"accuracy", "recall", "balanced_accuracy"})
MIN_COUNTRIES = 10
USE_ALL_PROCESSORS = -1


class ClassificationDataRepository(Protocol):
    """Repository interface needed by ClassificationService."""

    def country_means(
        self,
        indicator_codes: Sequence[str],
        first_year: int,
        last_year: int,
        *,
        sex: Sex = Sex.BOTH,
    ) -> list[CountryValue]: ...


@dataclass(frozen=True, slots=True)
class _Outcome:
    actual: pd.Series
    predicted: pd.Series
    best_parameters: dict[str, int | float | str] | None = None


def _holdout(
    pipeline: Pipeline,
    X: pd.DataFrame,
    y: pd.Series,
    request: ClassificationRequest,
) -> _Outcome:
    stratify_col = y if request.stratify else None
    try:
        X_train, X_test, y_train, y_test = train_test_split(
            X,
            y,
            test_size=request.test_size,
            random_state=request.random_state,
            stratify=stratify_col,
        )
    except ValueError as exc:
        raise InvalidQueryError(f"Cannot split dataset: {exc}") from exc

    pipeline.fit(X_train, y_train)
    preds = pd.Series(pipeline.predict(X_test), index=y_test.index)
    return _Outcome(actual=y_test, predicted=preds)


def _leave_one_out(pipeline: Pipeline, X: pd.DataFrame, y: pd.Series) -> _Outcome:
    predicted = cross_val_predict(pipeline, X, y, cv=LeaveOneOut())
    return _Outcome(actual=y, predicted=pd.Series(predicted, index=y.index))


def _values_to_try(
    algorithm: Algorithm, request: ClassificationRequest
) -> list[int | float | str]:
    if not algorithm.tuned_parameter:
        raise InvalidQueryError(
            f"Algorithm {algorithm.key!r} has no tunable parameter for nested cross-validation"
        )
    spec = next(p for p in algorithm.parameters if p.name == algorithm.tuned_parameter)
    raw_values = request.tuning_values or algorithm.default_tuning_values
    if len(raw_values) < 2:
        raise InvalidQueryError("Provide at least two candidate values to tune")
    return [spec.parse(v) for v in raw_values]


def _without_prefix(params: dict[str, object]) -> dict[str, int | float | str]:
    return {
        key.removeprefix("model__"): value  # type: ignore[misc]
        for key, value in params.items()
    }


def _tuned(
    pipeline: Pipeline, algorithm: Algorithm, request: ClassificationRequest
) -> GridSearchCV:
    inner_cv = StratifiedKFold(
        n_splits=request.inner_folds,
        shuffle=True,
        random_state=request.random_state,
    )
    return GridSearchCV(
        pipeline,
        param_grid={
            f"model__{algorithm.tuned_parameter}": _values_to_try(algorithm, request)
        },
        scoring=request.scoring,
        cv=inner_cv,
    )


def _nested(
    pipeline: Pipeline,
    algorithm: Algorithm,
    X: pd.DataFrame,
    y: pd.Series,
    request: ClassificationRequest,
) -> _Outcome:
    tuned = _tuned(pipeline, algorithm, request)
    predicted = cross_val_predict(
        tuned, X, y, cv=LeaveOneOut(), n_jobs=USE_ALL_PROCESSORS
    )
    best_parameters = _without_prefix(tuned.fit(X, y).best_params_)
    return _Outcome(
        actual=y,
        predicted=pd.Series(predicted, index=y.index),
        best_parameters=best_parameters,
    )


class ClassificationService:
    """Builds a leak-free country dataset and evaluates classifiers against a baseline."""

    def __init__(self, repository: ClassificationDataRepository) -> None:
        self._repository = repository

    def _period_table(
        self, indicator_codes: Sequence[str], period: tuple[int, int]
    ) -> pd.DataFrame:
        rows = self._repository.country_means(indicator_codes, period[0], period[1])
        return analysis_table(rows)

    def _dataset(
        self, threshold: float, feature_codes: tuple[str, ...]
    ) -> tuple[pd.DataFrame, pd.Series]:
        start = self._period_table((*feature_codes, LIFE_EXPECTANCY_CODE), START_PERIOD)
        end = self._period_table((LIFE_EXPECTANCY_CODE,), END_PERIOD)

        if LIFE_EXPECTANCY_CODE not in start.columns or LIFE_EXPECTANCY_CODE not in end.columns:
            raise InvalidQueryError(
                "Life expectancy observations are missing for the start or end period"
            )

        gain = end[LIFE_EXPECTANCY_CODE] - start[LIFE_EXPECTANCY_CODE]
        countries = start.assign(gain=gain).dropna(subset=["gain"])

        available_features = [code for code in feature_codes if code in countries.columns]
        if not available_features:
            raise InvalidQueryError("None of the feature indicators have start-period data")

        X = countries[available_features].dropna(how="all").copy()
        for code in LOG10_INDICATORS & set(X.columns):
            X[code] = log10(X[code])

        # Drop any country whose only present feature became NaN after log10.
        X = X.dropna(how="all")
        y = (countries.loc[X.index, "gain"] >= threshold).astype(int)

        if len(X) < MIN_COUNTRIES:
            raise InvalidQueryError(
                f"At least {MIN_COUNTRIES} countries with complete target are required (found {len(X)})"
            )
        if y.nunique() < 2:
            raise InvalidQueryError(
                f"Threshold {threshold} produces only one class; choose a threshold between the minimum and maximum gain"
            )
        return X, y

    def evaluate(self, request: ClassificationRequest) -> ClassificationResult:
        """Validate settings, assemble dataset without leakage, and evaluate the model."""
        if request.imputer_strategy not in VALID_IMPUTERS:
            raise InvalidQueryError(
                f"imputer_strategy must be one of {sorted(VALID_IMPUTERS)}"
            )
        if request.validation not in VALID_VALIDATIONS:
            raise InvalidQueryError(
                f"validation must be one of {sorted(VALID_VALIDATIONS)}"
            )
        if request.scoring not in VALID_SCORINGS:
            raise InvalidQueryError(
                f"scoring must be one of {sorted(VALID_SCORINGS)}"
            )
        if not (2 <= request.inner_folds <= 10):
            raise InvalidQueryError("inner_folds must be between 2 and 10")
        if not (0.05 <= request.test_size <= 0.5):
            raise InvalidQueryError("test_size must be between 0.05 and 0.5")

        algorithm: Algorithm = get_algorithm(request.algorithm)
        parsed_params = algorithm.parse(request.parameters)

        started = time.perf_counter()
        X, y = self._dataset(request.threshold, DEFAULT_FEATURES)
        pipeline = build_pipeline(
            algorithm,
            parsed_params,
            imputer_strategy=request.imputer_strategy,
            scale=request.scale,
        )

        if request.validation == "holdout":
            outcome = _holdout(pipeline, X, y, request)
        elif request.validation == "loo":
            outcome = _leave_one_out(pipeline, X, y)
        else:
            outcome = _nested(pipeline, algorithm, X, y, request)

        duration_ms = int((time.perf_counter() - started) * 1000)
        metrics = binary_metrics(outcome.actual.tolist(), outcome.predicted.tolist())

        misclassified = tuple(
            MisclassifiedCountry(
                country_iso3=str(idx[0]),
                country_name=str(idx[1]),
                actual=int(actual_val),
                predicted=int(pred_val),
            )
            for idx, actual_val, pred_val in zip(
                outcome.actual.index, outcome.actual, outcome.predicted, strict=True
            )
            if int(actual_val) != int(pred_val)
        )

        return ClassificationResult(
            algorithm_key=algorithm.key,
            algorithm_label=algorithm.label,
            parameters=parsed_params,
            validation=request.validation,
            threshold=request.threshold,
            imputer_strategy=request.imputer_strategy,
            scale=request.scale,
            feature_codes=tuple(str(c) for c in X.columns),
            n_total=len(X),
            n_evaluated=len(outcome.actual),
            n_positive=int(y.sum()),
            tp=metrics.tp,
            tn=metrics.tn,
            fp=metrics.fp,
            fn=metrics.fn,
            sensitivity=metrics.sensitivity,
            specificity=metrics.specificity,
            precision=metrics.precision,
            npv=metrics.npv,
            accuracy=metrics.accuracy,
            duration_ms=duration_ms,
            misclassified=misclassified,
            best_parameters=outcome.best_parameters,
        )
