# Lab 5: Data Analysis, Statistical Visualization & Classification

**Course:** CSP in Global Health / Advanced Global Health Analytics  
**Student:** Tudor Stanichevici  
**Topic:** Life Expectancy, Chronic Diseases, and Behavioral Risk Factors  
**Date:** 2026-12-02

---

## Task 5.1 – Analysis Plan

All analyses operate on **sovereign countries** stored in PostgreSQL (`country` joined with `observation` and `indicator`, using `sex = 'BTSX'`), aggregating observations into **one value per country** over a fixed multi-year window so every country has equal weight and missing single years do not drop countries unnecessarily.

### Analysis 1 – Relationship with a Control (Statistical Analysis)
- **Question:** Does adult tobacco prevalence (or alcohol consumption / health expenditure) go with lower or higher life expectancy at birth, and does that relationship hold among countries with the same GDP per capita?
- **Indicators used:**
  - `x` (default): `M_Est_tob_curr_std` — Age-standardized tobacco use prevalence (15+ years, `%`)
  - `y` (default): `WHOSIS_000001` — Life expectancy at birth (`years`)
  - `control` (optional, default `NY.GDP.PCAP.CD`): `NY.GDP.PCAP.CD` — GDP per capita (`current US$`, entered as `log10`)
  - Also selectable from the database: `SA_0000001400` (alcohol), `SH.XPD.CHEX.GD.ZS` (health expenditure), `SP.DYN.IMRT.IN` (infant mortality), `SH.IMM.MEAS` (measles immunization).
- **Unit of analysis & years:** One value per sovereign country, computed as the mean over **2015–2019** (the last five pre-COVID years, configurable on the page).
- **Method:** Pivot long country-mean rows into a wide table (one row per country, one column per indicator), apply `log10` to `NY.GDP.PCAP.CD`, compute **Pearson $r$** and **Spearman $\rho$**, fit a simple OLS line `y ~ x`, and when a control is selected fit a controlled OLS model `y ~ x + control` with 95% confidence intervals (`statsmodels`). Visualize with a server-built Plotly scatter plot colored by region plus the OLS fit line.
- **What a result would mean:** A large difference between Pearson $r$ and Spearman $\rho$ signals curvature or outliers. If the simple slope `y ~ x` shrinks substantially or its 95% confidence interval crosses `0` once `log10(GDP)` is added as a control, then national wealth was confounding the apparent association.

### Analysis 2 – Comparing Groups (Statistical Analysis)
- **Question:** Do life expectancy at birth and adult tobacco prevalence differ significantly across World Bank income groups (or geographic regions), or could the observed differences be random noise?
- **Indicators used:**
  - Default: `WHOSIS_000001` (Life expectancy at birth, `years`) and `M_Est_tob_curr_std` (Tobacco prevalence, `%`), selectable from any indicator in the database.
  - Grouping: World Bank `income_group` (`High income`, `Upper middle income`, `Lower middle income`, `Low income`) or `region` (at least 2 groups, each with at least 3 countries with data).
- **Unit of analysis & years:** One mean value per sovereign country over **2015–2019** (configurable).
- **Method:** Compute per-group country count `n`, `mean`, and `median`, and run a non-parametric rank-based test in SciPy: **Mann–Whitney U** for 2 groups, or **Kruskal–Wallis H** for 3 or more groups. Visualize with a server-built Plotly box plot showing all individual countries (`boxpoints="all"`).
- **What a result would mean:** A p-value `< 0.05` indicates that at least one group tends to have systematically higher or lower ranks than the others rather than random noise; a gap between mean and median reveals skewness within a group.

### Analysis 3 – Country Classification (Machine Learning Task)
- **Question:** From a country's 2000–2004 behavioral risk factors and baseline health/economic profile, can we predict whether its life expectancy will have risen by at least 4 years by 2015–2019?
- **Indicators used:**
  - **Target `y`:** Derived from `WHOSIS_000001` (WHO Life expectancy at birth). `y = 1` if `mean(2015–2019) - mean(2000–2004) >= threshold` (default `4.0` years, which splits countries roughly in half), else `0`. Countries missing either period are dropped.
  - **Features `X` (all averaged over 2000–2004):**
    1. `M_Est_tob_curr_std` — Tobacco use prevalence (%)
    2. `SA_0000001400` — Alcohol consumption per capita (litres)
    3. `SH.XPD.CHEX.GD.ZS` — Current health expenditure (% of GDP)
    4. `NY.GDP.PCAP.CD` — GDP per capita (entered as `log10`)
    5. `SP.DYN.IMRT.IN` — Infant mortality rate (per 1,000 live births)
- **Unit of analysis & years:** One row per sovereign country; features from **2000–2004**, outcome gain measured between **2000–2004** and **2015–2019**.
- **Why no information from the future leaks into the features:**
  1. Every feature in `X` is measured strictly in the start window (`2000–2004`), before the `2015–2019` outcome window begins.
  2. Each country appears as a single row, so the same country is never in both the training and test sets.
  3. Missing-value imputation (`SimpleImputer`) and feature scaling (`StandardScaler`) live inside a scikit-learn `Pipeline`, so they are fitted **only on the training fold** during evaluation and never on the test countries.
- **Baseline:** `DummyClassifier(strategy="most_frequent")`, which always predicts the majority class. Its accuracy reflects only class balance (with sensitivity `0` if the majority class is `0`); KNN and SVM are useful only if they clearly beat this baseline.
- **Algorithms & validation:**
  - Algorithms (all described once via `ParameterSpec` metadata): Baseline (`dummy`), **k-Nearest Neighbours (`knn`)**, and **Support Vector Machine (`svm`)**.
  - Validation methods: **Hold-out** (`train_test_split`, optionally stratified), **Leave-One-Out** (`LeaveOneOut`), and **Nested Cross-Validation** (`LeaveOneOut` outer loop + `GridSearchCV` with `StratifiedKFold` inner loop to tune `n_neighbors` or `C` honestly).
  - Metrics reported: Confusion matrix (`TP`, `TN`, `FP`, `FN`), Accuracy, Sensitivity (Recall), Specificity, Precision (PPV), and NPV.

---

## Task 5.5 – Results and Interpretation

*(To be completed after running the implemented analyses on the PostgreSQL database.)*
