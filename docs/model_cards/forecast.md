# Model Card: Next-Year Indicator Forecaster

## Model Details
- **Model:** `RandomForestRegressor` (scikit-learn), compared against a naive last-value baseline (`next year = this year`).
- **Default hyperparameters:** `n_estimators = 300`, `max_depth = 0` (unlimited), `min_samples_leaf = 5`, `lags = 3`, `random_state = 42`.
- **Explainability:** Exact `shap.TreeExplainer` over a 100-row training sample (global importance) and the selected country's next-year feature vector (waterfall contributions).

## Intended Use
- Educational exploration of short-term (1-year-ahead) national health/economic indicator forecasting on the `/forecast` page.
- Not intended for clinical, policy-critical, or multi-year forecasting without domain-specific covariates.

## Training & Evaluation Data
- **Source:** PostgreSQL data warehouse populated from WHO, World Bank, and OWID (`Observation` joined with `Country` and `Indicator`, `Sex.BOTH`).
- **Features & Target:** Each `(country, year)` row uses the indicator's previous `1..k` consecutive years (`lag_1..lag_k`) to predict `year`'s value. Missing years leave lags `NaN` (dropped rather than shifted across gaps).
- **Time-ordered split:** Trained strictly on `year < test_year`, evaluated on `test_year` (`2023`, `n_test = 215` countries), then retrained on all complete years (`<= 2023`) to forecast `2024`.

## Results (Best Run: `OWID_LIFE_EXPECTANCY`, `lags=3`, `ROU`)
- **Random Forest (default):** `MAE = 0.7715 years`, `RMSE = 1.5831 years`, `R² = 0.9503` (`n_train = 4,300`, `n_test = 215`).
- **Naive baseline:** `MAE = 0.9168 years`, `RMSE = 2.9138 years`, `R² = 0.8315`.
- **Comparison:** Beats the naive forecast by **0.1453 years** of MAE. Romania `2024` forecast: **76.161 years** (naive: **75.938 years**).

## Limitations
- **One test year:** A single test year (`2023`) is a small evaluation window; another year could rank models differently.
- **Unusual years:** COVID-19 caused sharp drops in 2020–2021 and rebounds afterwards; models trained on prior years cannot anticipate unprecedented shocks.
- **Trees cannot extrapolate:** A random forest never predicts above the highest training value it has seen, so steadily rising series may be slightly underestimated at the top end.
- **One year ahead only:** Forecasting further into the future would compound errors.
- **SHAP explains the model, not the world:** A high SHAP contribution for `lag_1` shows how the forest uses last year's value, not that last year's number causes next year's outcome.
