"""Algorithm registry, parameter specifications, and scikit-learn pipeline builder."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any, Literal

from sklearn.dummy import DummyClassifier
from sklearn.impute import SimpleImputer
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from app.errors import InvalidQueryError, UnknownAlgorithmError

ParameterValue = int | float | str
ParameterKind = Literal["int", "float", "choice"]


@dataclass(frozen=True, slots=True)
class ParameterSpec:
    """Single-source-of-truth description for one algorithm hyperparameter."""

    name: str
    label: str
    kind: ParameterKind
    default: ParameterValue
    help: str = ""
    minimum: float | None = None
    maximum: float | None = None
    choices: tuple[str, ...] = ()

    def parse(self, raw: Any) -> ParameterValue:
        """Convert and validate a raw parameter value according to this spec."""
        if self.kind == "choice":
            val = str(raw)
            if val not in self.choices:
                raise InvalidQueryError(
                    f"{self.name} must be one of {', '.join(self.choices)} (got {val!r})"
                )
            return val

        if isinstance(raw, bool):
            raise InvalidQueryError(f"{self.name} must be a {self.kind}, not a boolean")

        if self.kind == "int":
            try:
                num = float(raw)
                if not num.is_integer():
                    raise ValueError
                val_num: int | float = int(num)
            except (TypeError, ValueError) as exc:
                raise InvalidQueryError(f"{self.name} must be an integer") from exc
        else:
            try:
                val_num = float(raw)
            except (TypeError, ValueError) as exc:
                raise InvalidQueryError(f"{self.name} must be a number") from exc

        if self.minimum is not None and val_num < self.minimum:
            raise InvalidQueryError(
                f"{self.name} must be between {self.minimum} and {self.maximum}"
            )
        if self.maximum is not None and val_num > self.maximum:
            raise InvalidQueryError(
                f"{self.name} must be between {self.minimum} and {self.maximum}"
            )
        return val_num


@dataclass(frozen=True, slots=True)
class Algorithm:
    """Declarative specification of a scikit-learn classifier and its hyperparameters."""

    key: str
    label: str
    description: str
    parameters: tuple[ParameterSpec, ...]
    make: Callable[..., Any]
    tuned_parameter: str | None = None
    default_tuning_values: tuple[ParameterValue, ...] = ()
    explainable: bool = False

    def parse(self, raw_params: Mapping[str, Any] | None) -> dict[str, ParameterValue]:
        """Validate incoming parameters, reject unknown names, and fill defaults."""
        incoming = dict(raw_params or {})
        specs_by_name = {spec.name: spec for spec in self.parameters}

        unknown = sorted(set(incoming) - set(specs_by_name))
        if unknown:
            raise InvalidQueryError(
                f"Unknown parameter(s) for {self.key}: {', '.join(unknown)}"
            )

        parsed: dict[str, ParameterValue] = {}
        for spec in self.parameters:
            if spec.name in incoming and incoming[spec.name] is not None:
                parsed[spec.name] = spec.parse(incoming[spec.name])
            else:
                parsed[spec.name] = spec.default
        return parsed


def _make_dummy() -> DummyClassifier:
    return DummyClassifier(strategy="most_frequent")


ALGORITHMS: tuple[Algorithm, ...] = (
    Algorithm(
        key="dummy",
        label="Baseline (most frequent class)",
        description="Always predicts the majority class; a real model must beat it.",
        parameters=(),
        make=_make_dummy,
    ),
    Algorithm(
        key="knn",
        label="k-nearest neighbours (KNN)",
        description="Classifies each country by majority vote of its k closest neighbours.",
        parameters=(
            ParameterSpec(
                name="n_neighbors",
                label="k (neighbours)",
                kind="int",
                default=5,
                minimum=1,
                maximum=50,
                help="Small k follows noise; large k smooths toward the majority class",
            ),
            ParameterSpec(
                name="weights",
                label="Vote weights",
                kind="choice",
                default="uniform",
                choices=("uniform", "distance"),
                help="distance: closer neighbours carry more weight",
            ),
            ParameterSpec(
                name="metric",
                label="Distance metric",
                kind="choice",
                default="euclidean",
                choices=("euclidean", "manhattan"),
                help="How distance between two countries is measured",
            ),
        ),
        make=KNeighborsClassifier,
        tuned_parameter="n_neighbors",
        default_tuning_values=(1, 3, 5, 7, 9, 11, 15),
    ),
    Algorithm(
        key="svm",
        label="Support vector machine (SVM)",
        description="Finds a maximum-margin boundary separating the two classes.",
        parameters=(
            ParameterSpec(
                name="C",
                label="C (penalty)",
                kind="float",
                default=1.0,
                minimum=0.001,
                maximum=1000.0,
                help="Larger C: narrower margin, fewer training errors; too large overfits",
            ),
            ParameterSpec(
                name="kernel",
                label="Kernel",
                kind="choice",
                default="rbf",
                choices=("rbf", "linear"),
                help="linear: straight boundary; rbf: curved boundary",
            ),
            ParameterSpec(
                name="gamma",
                label="Gamma (rbf kernel)",
                kind="choice",
                default="scale",
                choices=("scale", "auto"),
                help="Controls how tightly each training country shapes the rbf boundary",
            ),
        ),
        make=SVC,
        tuned_parameter="C",
        default_tuning_values=(0.01, 0.1, 1.0, 10.0, 100.0),
    ),
)

_ALGORITHMS_BY_KEY: dict[str, Algorithm] = {alg.key: alg for alg in ALGORITHMS}


def get_algorithm(key: str) -> Algorithm:
    """Look up an Algorithm by key or raise UnknownAlgorithmError."""
    alg = _ALGORITHMS_BY_KEY.get(key)
    if alg is None:
        raise UnknownAlgorithmError(f"Unknown algorithm: {key!r}")
    return alg


def build_pipeline(
    algorithm: Algorithm,
    parameters: Mapping[str, ParameterValue],
    *,
    imputer_strategy: str,
    scale: bool,
) -> Pipeline:
    """Assemble a leak-free Pipeline: imputer -> optional scaler -> model."""
    steps: list[tuple[str, Any]] = [
        ("imputer", SimpleImputer(strategy=imputer_strategy))
    ]
    if scale:
        steps.append(("scaler", StandardScaler()))
    steps.append(("model", algorithm.make(**parameters)))
    return Pipeline(steps)
