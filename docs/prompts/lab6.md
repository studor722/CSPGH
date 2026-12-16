# AI Assistance Prompt Log — Prediction, Explainability, Testing & Documentation

**Course:** CSP in Global Health / Advanced Global Health Analytics  
**Student:** Tudor Stanichevici  
**Assistant & Model:** Gemini 4 Hydrogen  
**Date:** 2026-12-16  

---

## Prompt 1 – Planning the Forecasting Feature
- **Tool and model:** Gemini 4 Hydrogen
- **Date:** 2026-12-16
- **Prompt:**
  > "Hi! Can you look at my current project and help me plan how to add a next-year indicator forecasting page using a random forest and a naive baseline without leaking future years?"
- **Result:**
  - Reviewed the existing repository, ML pipeline, and REST API structure.
  - Agreed on forecasting next year's value from 1–5 previous years for all countries at once, using a naive last-value baseline and `shap` + `pytest-cov` for explainability and coverage (`ac40f0d`).
- **Your changes:**
  - Confirmed we should stick to core forecasting, SHAP explanations, 85% coverage + CI, and documentation without extra extensions.

---

## Prompt 2 – Lag Features, Naive Baseline, and Random Forest
- **Tool and model:** Gemini 4 Hydrogen
- **Date:** 2026-12-16
- **Prompt:**
  > "Let's build the backend forecasting logic first: load yearly values for an indicator, create 1 to 5 lag columns without shifting across missing years, train on years before the last year, evaluate both the random forest and the naive baseline on the last year, and write tests using synthetic data."
- **Result:**
  - Updated `requirements.txt`, `app/domain.py`, `app/repositories/analysis_repository.py`, `app/ml/algorithms.py`, and `app/ml/metrics.py`.
  - Created `app/ml/regressors.py`, `app/services/forecast_service.py`, `tests/synthetic_years.py`, `tests/test_ml_regressors.py`, and `tests/test_forecast_service.py` (commit `ac40f0d`).
- **Your changes:**
  - Aligned validation errors with the existing error module so HTTP 422 mapping works consistently.

---

## Prompt 3 – Forecasting REST Endpoints and Frontend Page
- **Tool and model:** Gemini 4 Hydrogen
- **Date:** 2026-12-16
- **Prompt:**
  > "Now add the REST endpoints to list available regressors and run a forecast evaluation, plus the new Forecast page with dynamic parameter inputs, a model-vs-naive metrics table, and a Plotly chart."
- **Result:**
  - Added regressor/forecast endpoints, DTOs, and Plotly chart builder in `app/dependencies.py`, `app/controllers/api/figures.py`, `app/controllers/api/schemas.py`, `app/controllers/api/ml_api.py`, and `tests/test_forecast_api.py` (commit `ebb8848`).
  - Added the Forecast page, shared parameter/DOM helpers, JS modules, and page shell test in `app/controllers/forecast_page_controller.py`, `app/main.py`, `app/templates/base.html`, `app/templates/forecast.html`, `app/static/js/*`, and `tests/test_forecast_page_controller.py` (commit `4eae0a1`).
- **Your changes:**
  - Checked the forecast verdict message so it clearly states the MAE difference in the indicator's unit.

---

## Prompt 4 – SHAP Explanations for the Random Forest
- **Tool and model:** Gemini 4 Hydrogen
- **Date:** 2026-12-16
- **Prompt:**
  > "Add an option to explain the random forest forecast with SHAP, returning global feature importance and a waterfall breakdown for the selected country, and reject SHAP when the naive baseline is chosen."
- **Result:**
  - Added SHAP calculation and validation in `app/services/forecast_service.py`, `app/controllers/api/figures.py`, `app/controllers/api/schemas.py`, `app/controllers/api/ml_api.py`, `tests/test_forecast_service.py`, and `tests/test_forecast_api.py` (commit `283d828`).
  - Added the SHAP checkbox and explanation charts to `app/templates/forecast.html`, `app/static/js/forecast-view.js`, `app/static/js/forecast-page.js`, and `tests/test_forecast_page_controller.py` (commit `2477c80`).
- **Your changes:**
  - Verified that the SHAP contributions plus the base value sum to the predicted value.

---

## Prompt 5 – Coverage, ETL Tests, and GitHub Actions CI
- **Tool and model:** Gemini 4 Hydrogen
- **Date:** 2026-12-16
- **Prompt:**
  > "Set up branch test coverage with an 85% minimum, add tests for the untested ETL cleaning, transform, and load code until we pass the floor, and add a GitHub Actions workflow with PostgreSQL."
- **Result:**
  - Added `.coveragerc`, `.github/workflows/tests.yml`, `tests/test_etl_clean.py`, `tests/test_etl_transform.py`, `tests/test_etl_pipeline.py`, and updated `tests/test_analysis_repository.py`, raising coverage from 72.57% to 85.84% across 123 tests (commit `476c7de`).
- **Your changes:**
  - Added mocked HTTP tests for the OWID, WHO, and World Bank extractors and import runner so the full suite passes 85% branch coverage without needing external network access.

---

## Prompt 6 – Architecture, Model Card, README, and Results
- **Tool and model:** Gemini 4 Hydrogen
- **Date:** 2026-12-16
- **Prompt:**
  > "Update the README with a documentation index and coverage command, write the architecture diagram and forecast model card, and record the real-data forecast runs, SHAP interpretation, and coverage numbers."
- **Result:**
  - Updated `README.md` and created `docs/architecture.md`, `docs/model_cards/forecast.md`, `docs/lab6_results.md`, and `docs/prompts/lab6.md`.
- **Your changes:**
  - Ran the four forecasting configurations and Romania's SHAP breakdown against the local database and recorded the observed metrics.
