# Lab 6 Results: Prediction, Explainability, Testing, and Documentation

**Course:** CSP in Global Health  
**Student:** Tudor Stanichevici  
**Date:** 2026-12-16  

---

## Task 6.1: Prediction Plan

- **Task:** Forecast next year's value of an indicator (`OWID_LIFE_EXPECTANCY` by default) for every sovereign country at once.
- **Target (`y`):** Indicator value in year `t`.
- **Features (`X`):** Previous `1..k` consecutive years (`lag_1..lag_k`, `1 <= k <= 5`) built per country after reindexing to a complete year grid, so missing years leave lags `NaN` instead of pulling older years forward.
- **No future leakage:** Training uses only rows with `year < test_year` (`<= 2022`), evaluation runs on `test_year` (`2023`), and only after evaluation is a final model fit on all complete years (`<= 2023`) to forecast `2024`.
- **Baseline:** Naive last-value forecast (`next year = this year`, reading `lag_1`), evaluated on the exact same `test_year` rows.

---

## Task 6.3: Four Forecast Runs (`OWID_LIFE_EXPECTANCY`, Target Country `ROU`)

Evaluated on `test_year = 2023` (`n_test = 215` countries), forecasting `2024`:

| Run | Settings | `n_train` | Model MAE (years) | Model RMSE | Model R² | Naive MAE | `ROU` 2024 Forecast |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Naive (`lags=3`) | 4,300 | 0.9168 | 2.9138 | 0.8315 | 0.9168 | 75.938 |
| 2 | **Random Forest default** (`lags=3, trees=300, max_depth=0, min_samples_leaf=5`) | 4,300 | **0.7715** | 1.5831 | 0.9503 | 0.9168 | **76.161** |
| 3 | Random Forest (`lags=5, trees=300, max_depth=10, min_samples_leaf=2`) | 3,870 | 0.8499 | 1.5643 | 0.9514 | 0.9168 | 76.032 |
| 4 | Random Forest (`lags=2, trees=500, max_depth=6, min_samples_leaf=3`) | 4,515 | 0.8192 | 1.5446 | 0.9527 | 0.9168 | 76.131 |

**Best run:** The default Random Forest (`lags=3, trees=300, max_depth=0, min_samples_leaf=5`) achieved the lowest MAE (**0.7715 years**), clearly beating the naive baseline (**0.9168 years**) by **0.1453 years** of MAE and cutting RMSE nearly in half (1.5831 vs. 2.9138).

![Forecast Result and Chart on /forecast](img/lab6_forecast_result.png)

---

## Task 6.4: SHAP Interpretation for Romania (`ROU`, `lags=5`)

- **Model average (`base_value`):** `71.4606` years
- **Global importance (mean |SHAP| over 100 training rows):** `lag_1` (`5.5513`) dominates `lag_3` (`0.3769`), `lag_2` (`0.3089`), `lag_4` (`0.1180`), and `lag_5` (`0.0641`).
- **Romania `2024` waterfall (`76.032` years):**
  - `lag_1` (`2023 = 75.94`): `+3.8031`
  - `lag_2` (`2022 = 75.26`): `+0.3674`
  - `lag_3` (`2021 = 72.74`): `+0.3007`
  - `lag_4` (`2020 = 74.05`): `+0.0370`
  - `lag_5` (`2019 = 75.33`): `+0.0630`
  - Sum: `71.4606 + 3.8031 + 0.3674 + 0.3007 + 0.0370 + 0.0630 = 76.0318` years.
- **Why this does not prove a cause:** SHAP measures how much the Random Forest relies on each lagged value to make its prediction—not causal influence. Actual life expectancy is driven by healthcare, income, lifestyle, and public health events; `lag_1` simply summarizes a country's recent level.

![SHAP Global Feature Importance and Romania Waterfall on /forecast](img/lab6_forecast_shap.png)

---

## Task 6.5: Test Coverage Before and After

- **Before (`99 passed`):** `72.57%` total branch+line coverage (`fail_under = 85` failed). The least-tested modules were `etl/clean.py` (22%), `etl/load.py` (22%), `etl/import_runner.py` (29%), `etl/transform_*.py` (29–32%), and `etl/extract_*.py` (18–35%).
- **After adding `test_etl_clean.py`, `test_etl_transform.py`, `test_etl_pipeline.py`, and `test_all_yearly_values` (`123 passed`):** **`85.84%`** total coverage (`etl/clean.py`: 99%, `etl/import_runner.py`: 93%, `etl/extract_owid.py`: 96%, `etl/extract_worldbank.py`: 93%), passing the `85%` floor in `.coveragerc` and `.github/workflows/tests.yml`.
