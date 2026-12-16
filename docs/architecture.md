# Architecture Overview

## End-to-End Flow

```mermaid
flowchart LR
    Sources["WHO / World Bank / OWID"] --> ETL["etl/ (extract, transform, clean, load)"]
    ETL --> DB[("PostgreSQL Warehouse")]
    DB --> Repos["app/repositories/ (SQLAlchemy queries & aggregations)"]
    Repos --> Services["app/services/ (business rules, ML & SHAP)"]
    Services --> Web["app/controllers/ (SSR pages + /api REST DTOs)"]
    Web --> Browser["Browser (Jinja2 + modular ES6 JS / Plotly / Chart.js)"]
```

## One-Way Layered Architecture

Dependencies flow strictly downward and are enforced automatically by `tests/test_architecture.py`:

1. **Shared Core (`app/domain.py`, `app/models.py`, `app/errors.py`):**
   Pure frozen dataclasses, SQLAlchemy ORM models (`Source`, `Country`, `Indicator`, `Observation`, `ImportLog`), and domain exceptions (`UnknownIndicatorError`, `UnknownAlgorithmError`, `InvalidQueryError`). Zero FastAPI imports.
2. **Data Access (`app/repositories/`):**
   - `ObservationRepository`: paginated queries, filter options, and baselines.
   - `PeriodAverageRepository`: SQL period-bucketing aggregations.
   - `AnalysisRepository`: country-level means (`country_means()`) and full yearly panels (`all_yearly_values()`).
3. **Machine Learning (`app/ml/`):**
   - `algorithms.py`: `ParameterSpec`, `Algorithm`, leak-free `Pipeline` builder, and binary classifiers (KNN, SVM, Dummy).
   - `regressors.py`: `LastValueRegressor` (naive baseline) and `RandomForestRegressor` with declarative `ParameterSpec`s and `explainable` flag.
   - `metrics.py`: `binary_metrics()` and `regression_metrics()` (MAE, RMSE, R²).
4. **Services (`app/services/`):**
   - `ObservationService`, `EtlService`, `PeriodAverageService`, `AnalysisService`, `ClassificationService`, and `ForecastService` (lag construction, time-ordered train/test split, next-year forecast, and on-demand `shap.TreeExplainer` explanations).
5. **Presentation (`app/controllers/`, `app/templates/`, `app/static/js/`):**
   - **SSR pages:** `/calculator`, `/observations`, `/actions/*`.
   - **CSR pages:** `/period-averages`, `/analysis`, `/classification`, `/forecast`.
   - **REST API (`/api/*`):** Pydantic DTOs in `schemas.py`, Plotly builders in `figures.py`, and OpenAPI docs at `/api/docs`.
   - **Browser JS:** layered into `api-client.js` (only `fetch()`), `*-model.js` (pure logic), `*-view.js` (DOM + Plotly/Chart.js), `*-page.js` (controller + `AbortController`), and shared `parameters.js` / `dom.js`.
