# Lab 5: AI Assistance Prompt Log

**Course:** CSP in Global Health / Advanced Global Health Analytics  
**Student:** Tudor Stanichevici  
**Assistant & Model:** Gemini 4 Neon (Medium)  
**Date:** 2026-12-02

---

## Prompt 1 – Lab 5 Dependencies and Analysis Plan (Task 5.1)
- **Tool and model:** Gemini 4 Neon (Medium)
- **Date:** 2026-12-02
- **Prompt:**
  > "Review the indicators currently stored in my PostgreSQL database and my Lab 1 topic (Life Expectancy, Chronic Diseases, and Behavioral Risk Factors). Add scipy, statsmodels, plotly, and scikit-learn to requirements.txt, and write the Task 5.1 analysis plan in docs/lab5_results.md covering a controlled relationship analysis, a group comparison across income groups/regions, and a leak-free country classification task with baseline, KNN, and SVM."
- **Result:**
  - Updated `requirements.txt` with `scipy`, `statsmodels`, `plotly`, and `scikit-learn`.
  - Created `docs/lab5_results.md` with the Task 5.1 plan for all three analyses.
  - Created `docs/prompts/lab5.md`.
- **Your changes:**
  - Confirmed the selected indicators (`WHOSIS_000001`, `M_Est_tob_curr_std`, `SA_0000001400`, `SH.XPD.CHEX.GD.ZS`, `NY.GDP.PCAP.CD`, `SP.DYN.IMRT.IN`) and agreed on iterative backend/frontend commits.

---

## Prompt 2 – Country Means Repository and Relationship Service (Backend)
- **Tool and model:** Gemini 4 Neon (Medium)
- **Date:** 2026-12-02
- **Prompt:**
  > "Build the backend data access and service layers for the indicator relationship analysis: centralize domain errors in app/errors.py, add AnalysisRepository.country_means() in PostgreSQL (including both region and income_group), add a reusable long-to-wide analysis_table module with log10 scaling for GDP per capita, and implement AnalysisService.relationship() with Pearson r, Spearman rho, simple OLS (y ~ x), and controlled OLS (y ~ x + control) with 95% confidence intervals. Add PostgreSQL repository tests and fake-repository unit tests verifying that controlling for a confounder removes a spurious slope."
- **Result:**
  - Created `app/errors.py`, `app/repositories/analysis_repository.py`, `app/services/analysis_table.py`, `app/services/analysis_service.py`, `tests/test_analysis_repository.py`, and `tests/test_analysis_service.py`.
  - Updated `app/domain.py` and `app/services/period_average_service.py`.
  - All 56 tests pass (including architecture dependency tests).
- **Your changes:**
  - Verified that `country_means()` returns both `region` and `income_group` so the upcoming group comparison and classification analyses can reuse it without modifying the repository query.

---

## Prompt 3 – Relationship REST Endpoint, Plotly Figure, and Error Mapping (Backend)
- **Tool and model:** Gemini 4 Neon (Medium)
- **Date:** 2026-12-02
- **Prompt:**
  > "Expose GET /api/analysis/relationship in app/controllers/api/analysis_api.py with Pydantic DTOs in schemas.py, a shared domain_errors_as_http() context manager in app/controllers/api/errors.py (reused by period_average_api.py), and a server-side Plotly scatter_with_line() builder in app/controllers/api/figures.py. Wire get_analysis_service in dependencies.py, register the router in main.py, and add API tests verifying the JSON shape, Plotly figure traces, and 404/422 status codes."
- **Result:**
  - Created `app/controllers/api/errors.py`, `app/controllers/api/figures.py`, `app/controllers/api/analysis_api.py`, and `tests/test_analysis_api.py`.
  - Updated `app/controllers/api/period_average_api.py`, `app/controllers/api/schemas.py`, `app/dependencies.py`, and `app/main.py`.
  - All 61 tests pass.
- **Your changes:**
  - Kept Plotly figure generation strictly inside `app/controllers/api/figures.py` so the service layer stays free of presentation logic.

---

## Prompt 4 – Analysis Page Shell, Relationship Form, and Plotly Rendering (Frontend)
- **Tool and model:** Gemini 4 Neon (Medium)
- **Date:** 2026-12-02
- **Prompt:**
  > "Create the client-side /analysis page for the relationship analysis: add a shared templating.py module exposing the Plotly.js CDN URL matching the installed Python plotly version, add GET /analysis in analysis_page_controller.py (excluded from OpenAPI), add an Analysis link to base.html, build analysis.html with the relationship form (defaulting to tobacco prevalence vs life expectancy controlled by GDP per capita), results table, and plain-language explanations of each statistic for non-statisticians, and add modular JS files (api-client.js, analysis-model.js, analysis-view.js, analysis-page.js) that call Plotly.react(). Add page shell tests."
- **Result:**
  - Created `app/controllers/templating.py`, `app/controllers/analysis_page_controller.py`, `app/templates/analysis.html`, `app/static/js/analysis-model.js`, `app/static/js/analysis-view.js`, `app/static/js/analysis-page.js`, and `tests/test_analysis_page_controller.py`.
  - Updated `app/main.py`, `app/templates/base.html`, and `app/static/js/api-client.js`.
  - All 63 tests pass.
- **Your changes:**
  - Added light/dark theme adaptation in `analysis-view.js` so Plotly charts stay readable in both light and dark modes matching `base.html`.

---

## Prompt 5 – Group Comparison Service, Box Plot, and REST Endpoint (Backend)
- **Tool and model:** Gemini 4 Neon (Medium)
- **Date:** 2026-12-02
- **Prompt:**
  > "Add the backend for comparing an indicator across World Bank income groups or geographic regions: define group-comparison domain types, implement AnalysisService.compare_groups() reusing AnalysisRepository.country_means() with per-group n/mean/median and SciPy Mann-Whitney U (2 groups) or Kruskal-Wallis H (3+ groups), add figures.box_plot() with boxpoints='all', expose GET /api/analysis/group-comparison with DTOs in schemas.py, and add service and API tests."
- **Result:**
  - Updated `app/domain.py`, `app/services/analysis_service.py`, `app/controllers/api/figures.py`, `app/controllers/api/schemas.py`, `app/controllers/api/analysis_api.py`, `tests/test_analysis_service.py`, and `tests/test_analysis_api.py`.
  - All 70 tests pass.
- **Your changes:**
  - Ordered World Bank income groups from High income down to Low income so the box plot and summary table read naturally from wealthiest to lowest-income countries.

---

## Prompt 4 – Analysis Page Shell, Relationship Form, and Plotly Rendering (Frontend)
- **Tool and model:** Gemini 4 Neon (Medium)
- **Date:** 2026-12-02
- **Prompt:**
  > "Create the client-side /analysis page for the relationship analysis: add a shared templating.py module exposing the Plotly.js CDN URL matching the installed Python plotly version, add GET /analysis in analysis_page_controller.py (excluded from OpenAPI), add an Analysis link to base.html, build analysis.html with the relationship form (defaulting to tobacco prevalence vs life expectancy controlled by GDP per capita), results table, and plain-language explanations of each statistic for non-statisticians, and add modular JS files (api-client.js, analysis-model.js, analysis-view.js, analysis-page.js) that call Plotly.react(). Add page shell tests."
- **Result:**
  - Created `app/controllers/templating.py`, `app/controllers/analysis_page_controller.py`, `app/templates/analysis.html`, `app/static/js/analysis-model.js`, `app/static/js/analysis-view.js`, `app/static/js/analysis-page.js`, and `tests/test_analysis_page_controller.py`.
  - Updated `app/main.py`, `app/templates/base.html`, and `app/static/js/api-client.js`.
  - All 63 tests pass.
- **Your changes:**
  - Added light/dark theme adaptation in `analysis-view.js` so Plotly charts stay readable in both light and dark modes matching `base.html`.

---

## Prompt 5 – Group Comparison Service, Box Plot, and REST Endpoint (Backend)
- **Tool and model:** Gemini 4 Neon (Medium)
- **Date:** 2026-12-02
- **Prompt:**
  > "Add the backend for comparing an indicator across World Bank income groups or geographic regions: define group-comparison domain types, implement AnalysisService.compare_groups() reusing AnalysisRepository.country_means() with per-group n/mean/median and SciPy Mann-Whitney U (2 groups) or Kruskal-Wallis H (3+ groups), add figures.box_plot() with boxpoints='all', expose GET /api/analysis/group-comparison with DTOs in schemas.py, and add service and API tests."
- **Result:**
  - Updated `app/domain.py`, `app/services/analysis_service.py`, `app/controllers/api/figures.py`, `app/controllers/api/schemas.py`, `app/controllers/api/analysis_api.py`, `tests/test_analysis_service.py`, and `tests/test_analysis_api.py`.
  - All 70 tests pass.
- **Your changes:**
  - Ordered World Bank income groups from High income down to Low income so the box plot and summary table read naturally from wealthiest to lowest-income countries.

---

## Prompt 6 – Group Comparison Section on the Analysis Page (Frontend)
- **Tool and model:** Gemini 4 Neon (Medium)
- **Date:** 2026-12-02
- **Prompt:**
  > "Add the group comparison panel to /analysis: add a second <section data-analysis='groups'> in analysis.html with indicator, group_by (income_group or region), and year inputs plus plain-language explanations of rank-based tests, p-values, and mean vs. median; add fetchGroupComparison() in api-client.js, groupComparisonTable() in analysis-model.js, register it in analysis-page.js, and extend test_analysis_page_controller.py."
- **Result:**
  - Updated `app/templates/analysis.html`, `app/static/js/api-client.js`, `app/static/js/analysis-model.js`, `app/static/js/analysis-page.js`, and `tests/test_analysis_page_controller.py`.
  - All 70 tests pass.
- **Your changes:**
  - Reused the existing `AnalysisView` and `ANALYSES` dispatch table so no chart-rendering or form-handling code had to be duplicated.

---

## Prompt 7 – ML Algorithms, Binary Metrics, and Classification Service (Backend)
- **Tool and model:** Gemini 4 Neon (Medium)
- **Date:** 2026-12-02
- **Prompt:**
  > "Implement the backend machine learning layer and ClassificationService without data leakage: define ParameterSpec, Algorithm, ALGORITHMS (DummyClassifier baseline, KNN, and SVM), and build_pipeline() (SimpleImputer -> optional StandardScaler -> model) in app/ml/algorithms.py; implement binary_metrics() with safe zero-division in app/ml/metrics.py; add ClassificationService in app/services/classification_service.py using 2000-2004 features (tobacco, alcohol, health expenditure, log10 GDP, infant mortality) to predict 2015-2019 life expectancy gain >= threshold with hold-out and leave-one-out validation. Test on ~180 synthetic countries."
- **Result:**
  - Created `app/ml/__init__.py`, `app/ml/algorithms.py`, `app/ml/metrics.py`, `app/services/classification_service.py`, `tests/synthetic_countries.py`, `tests/test_ml_core.py`, and `tests/test_classification_service.py`.
  - Updated `app/domain.py`.
  - All 76 tests pass; both KNN and SVM beat the baseline on Leave-One-Out.
- **Your changes:**
  - Included ~5% missingness in `tests/synthetic_countries.py` so the tests verify that `SimpleImputer` runs inside the pipeline rather than failing on incomplete countries.

---

## Prompt 8 – Machine Learning REST Endpoints and Validation Tests (Backend)
- **Tool and model:** Gemini 4 Neon (Medium)
- **Date:** 2026-12-02
- **Prompt:**
  > "Expose GET /api/ml/algorithms and POST /api/ml/classification/evaluations in app/controllers/api/ml_api.py with Pydantic schemas in schemas.py (validating fixed ranges and literals before the service runs, while delegating algorithm-specific parameter checks to the service), wire get_classification_service in dependencies.py, register ml_api.router in main.py, and add API tests covering algorithm metadata, default evaluation requests, and 404/422 error responses."
- **Result:**
  - Created `app/controllers/api/ml_api.py` and `tests/test_ml_api.py`.
  - Updated `app/controllers/api/schemas.py`, `app/dependencies.py`, and `app/main.py`.
  - All 82 tests pass.
- **Your changes:**
  - Used a synchronous `def` route for `POST /api/ml/classification/evaluations` so FastAPI executes CPU-bound scikit-learn evaluations in its worker thread pool without blocking other requests.

---

## Prompt 9 – Classification Page Shell, Dynamic Parameter Inputs, and Run Comparison (Frontend)
- **Tool and model:** Gemini 4 Neon (Medium)
- **Date:** 2026-12-02
- **Prompt:**
  > "Build the client-side /classification page: add GET /classification in classification_page_controller.py (excluded from OpenAPI), add a Classification tab to base.html, create classification.html with algorithm/data/validation forms, confusion matrix, metrics table, misclassified countries list, run history comparison table, Plotly bar chart, and plain-language explanations of all five metrics; add postJson(), fetchAlgorithms(), and evaluateClassification() to api-client.js; and add classification-model.js (RunHistory, changedSettings, comparisonFigure), classification-view.js (dynamic parameter inputs built from /api/ml/algorithms), classification-page.js, and page shell tests."
- **Result:**
  - Created `app/controllers/classification_page_controller.py`, `app/templates/classification.html`, `app/static/js/classification-model.js`, `app/static/js/classification-view.js`, `app/static/js/classification-page.js`, and `tests/test_classification_page_controller.py`.
  - Updated `app/main.py`, `app/templates/base.html`, and `app/static/js/api-client.js`.
  - All 84 tests pass.
- **Your changes:**
  - Highlighted only the settings that differ between ticked runs in `classification-model.js` (`changedSettings`) so changing one hyperparameter at a time stands out visually.

---

## Prompt 10 – Nested Cross-Validation with GridSearchCV (Backend Extension)
- **Tool and model:** Gemini 4 Neon (Medium)
- **Date:** 2026-12-02
- **Prompt:**
  > "Extend ClassificationService and the ML REST API to support nested cross-validation (validation='nested'): add inner_folds, scoring (accuracy, recall, balanced_accuracy), and tuning_values to ClassificationRequest and ClassificationRequestBody; implement _nested() using LeaveOneOut() as the outer loop with n_jobs=-1 and GridSearchCV with StratifiedKFold as the inner loop to tune n_neighbors (KNN) or C (SVM) honestly, returning best_parameters tuned on all countries; reject nested CV for the dummy baseline; and add service and API tests."
- **Result:**
  - Updated `app/domain.py`, `app/services/classification_service.py`, `app/controllers/api/schemas.py`, `tests/test_classification_service.py`, and `tests/test_ml_api.py`.
  - All 86 tests pass.
- **Your changes:**
  - Parallelized the outer Leave-One-Out loop (`n_jobs=-1`) rather than the inner search so worker processes are spawned once per request.

---

## Prompt 11 – Nested Cross-Validation Controls on the Classification Page (Frontend)
- **Tool and model:** Gemini 4 Neon (Medium)
- **Date:** 2026-12-02
- **Prompt:**
  > "Add the nested cross-validation controls to /classification: add the 'Nested cross-validation (LOO + GridSearchCV)' option in classification.html with inner_folds, scoring (accuracy, recall, balanced_accuracy), and comma-separated tuning_values inputs; update classification-view.js to toggle nested-only inputs and prefill candidate values from the selected algorithm metadata; include nested settings in classification-model.js; and extend test_classification_page_controller.py."
- **Result:**
  - Updated `app/templates/classification.html`, `app/static/js/classification-view.js`, `app/static/js/classification-model.js`, and `tests/test_classification_page_controller.py`.
  - All 86 tests pass.
- **Your changes:**
  - Auto-populated the candidate values input from each algorithm's `default_tuning_values` whenever the selected algorithm changes.

---

## Prompt 12 – Real-Data Execution, Screenshots, and Task 5.5 Interpretation
- **Tool and model:** Gemini 4 Neon (Medium)
- **Date:** 2026-12-02
- **Prompt:**
  > "Run all three analyses (relationship with confounding control, income-group comparison, and baseline/KNN/SVM/Nested-CV classification) against the live PostgreSQL database, capture browser screenshots of /analysis and /classification into docs/img/, and complete Task 5.5 in docs/lab5_results.md with the real numbers, certainty measures (p-values, 95% CIs, LOO & Nested CV), run comparison table, and methodological limits."
- **Result:**
  - Captured `docs/img/lab5_analysis_relationship.png`, `docs/img/lab5_analysis_groups.png`, and `docs/img/lab5_classification_runs.png` with 0 browser console/network errors.
  - Completed Task 5.5 in `docs/lab5_results.md`.
- **Your changes:**
  - Verified both tobacco prevalence and health expenditure confounding effects against `log10(GDP per capita)`, and compared 6 classification runs (starting with the baseline and including Nested CV).
