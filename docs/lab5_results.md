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

All results below were generated directly against the live PostgreSQL warehouse (`global_health`) through `/analysis` and `/classification`.

### 1. Relationship with a Control (`2015–2019`)

![Relationship between tobacco prevalence and life expectancy](img/lab5_analysis_relationship.png)

| Analysis (`2015–2019`) | Countries (`n`) | Pearson $r$ | Spearman $\rho$ | Simple slope `y ~ x` (95% CI) | Controlled slope `y ~ x + log10(GDP)` (95% CI) |
| --- | ---: | ---: | ---: | --- | --- |
| Tobacco prevalence (`M_Est_tob_curr_std`) vs. Life expectancy (`WHOSIS_000001`) | 160 | `0.266` (`p < 0.001`) | `0.288` (`p < 0.001`) | `+0.192` (`0.082` to `0.301`) | `+0.088` (`0.029` to `0.147`) |
| Health expenditure (`SH.XPD.CHEX.GD.ZS`) vs. Life expectancy (`WHOSIS_000001`) | 182 | `0.277` (`p < 0.001`) | `0.403` (`p < 0.001`) | `+0.787` (`0.385` to `1.189`) | `-0.006` (`-0.254` to `0.242`) |

- **What the numbers say:**
  - For **tobacco prevalence vs. life expectancy**, the unadjusted slope is counterintuitively positive (`+0.192` years per percentage point of smoking). That does *not* mean smoking extends life—rather, wealthier European and East Asian countries have historically had higher smoking prevalence alongside far better healthcare and sanitation than low-income nations. Once we control for `log10(GDP per capita)`, the slope drops by more than half (`+0.088`), confirming strong socioeconomic confounding.
  - For **health expenditure (% of GDP) vs. life expectancy**, the confounding effect is even starker: Spearman $\rho = 0.403$ is noticeably higher than Pearson $r = 0.277$ (curved/outlier-sensitive relationship), and the simple slope (`+0.787`, 95% CI `0.385` to `1.189`) collapses completely to **`-0.006`** (`-0.254` to `0.242`, clearly containing `0`) once `log10(GDP per capita)` is controlled for.
- **How sure the result is:** Both simple slopes have 95% confidence intervals far above `0` (`p < 0.001`), whereas for health expenditure the controlled 95% CI straddles `0`, showing no clear linear effect of spending share independent of national wealth.
- **Limits:** Ecological cross-sectional country means cannot prove individual-level causation (ecological fallacy); tobacco prevalence (`n = 160`) is missing for 25 WHO countries and relies on WHO modelled estimates; residual confounders (nutrition, education, infectious disease burden) remain uncontrolled.

---

### 2. Comparing Groups Across World Bank Income Groups (`2015–2019`)

![Life expectancy across World Bank income groups](img/lab5_analysis_groups.png)

- **Test result:** **Kruskal–Wallis H = `120.78`, `p < 0.001`** (`p = 5.25 × 10^-26`), across 185 sovereign countries in 4 World Bank income groups:
  - **High income** (`n = 58`): mean `79.31` yrs, median `80.85` yrs
  - **Upper middle income** (`n = 55`): mean `73.57` yrs, median `74.02` yrs
  - **Lower middle income** (`n = 47`): mean `67.55` yrs, median `67.72` yrs
  - **Low income** (`n = 25`): mean `62.14` yrs, median `62.12` yrs
- **What the numbers say:** Median life expectancy rises monotonically by ~`18.7` years from Low income (`62.12`) to High income (`80.85`). In High income countries, the mean (`79.31`) is `1.54` years below the median (`80.85`), revealing a left-skewed tail of a few high-income nations with lower longevity.
- **How sure the result is:** The non-parametric Kruskal–Wallis test (`p < 0.001`) makes no normality assumption and confirms the income gradient is not random noise.
- **Limits:** Kruskal–Wallis establishes that at least one group differs without isolating every pair; the Low income group has fewer countries (`n = 25`); and 5-year averages (`2015–2019`) exclude the post-2020 COVID-19 mortality shock.

---

### 3. Country Classification (`2000–2004` Features → `2015–2019` Gain ≥ 4 Years)

![Classification runs and comparison chart](img/lab5_classification_runs.png)

Evaluated on **185 sovereign countries** (`83` gained ≥ `4.0` years; `102` did not) using `2000–2004` averages of tobacco prevalence, alcohol consumption, health expenditure, `log10(GDP per capita)`, and infant mortality, with `median` imputation inside the scikit-learn `Pipeline`.

| Run | Changed Setting | Validation | TP / TN / FP / FN | Accuracy | Sensitivity | Specificity | Precision (PPV) | NPV |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| **#1 Baseline (`dummy`)** | Baseline | LOO | `0 / 102 / 0 / 83` | `55.1%` | `0.0%` | `100.0%` | `—` | `55.1%` |
| **#2 KNN (`k=5`, scaled)** | `algorithm=knn` | LOO | `55 / 86 / 16 / 28` | `76.2%` | `66.3%` | `84.3%` | `77.5%` | `75.4%` |
| **#3 KNN (`k=1`, scaled)** | `n_neighbors=1` | LOO | `52 / 74 / 28 / 31` | `68.1%` | `62.7%` | `72.5%` | `65.0%` | `70.5%` |
| **#4 KNN (`k=5`, unscaled)** | `scale=false` | LOO | `61 / 84 / 18 / 22` | `78.4%` | `73.5%` | `82.4%` | `77.2%` | `79.2%` |
| **#5 SVM (`C=1`, `rbf`, scaled)** | `algorithm=svm` | LOO | `52 / 94 / 8 / 31` | `78.9%` | `62.7%` | `92.2%` | `86.7%` | `75.2%` |
| **#6 KNN Nested CV (`inner=5`)** | `validation=nested` (`k=11` on all data) | Nested LOO+GridSearchCV | `52 / 95 / 7 / 31` | `79.5%` | `62.7%` | `93.1%` | `88.1%` | `75.4%` |

- **What the numbers say:**
  - The **baseline** (`DummyClassifier`) always predicts "did not gain ≥ 4 years", achieving `55.1%` accuracy only because `102/185` countries are in the majority class, with `0.0%` sensitivity and undefined precision (`—`).
  - **KNN (`k=5`, scaled)** jumps to **`76.2%`** accuracy (`+21.1` percentage points over baseline), catching `66.3%` of high-gain countries. Reducing `k` from `5` to `1` (`#3`) drops accuracy to `68.1%` because `k=1` copies the single closest neighbor and overfits noise.
  - Switching off scaling (`#4`) leaves infant mortality (range ~`2–120`) dominating Euclidean distance; because high starting infant mortality strongly predicts catch-up longevity gains, unscaled KNN still scores well (`78.4%`) here, though it effectively ignores the smaller-scale indicators like `log10(GDP)` and health expenditure.
  - **SVM (`C=1`, `rbf`, scaled)** reaches **`78.9%`** accuracy with very high specificity (`92.2%`) and precision (`86.7%`, only `8` false positives).
  - **Nested Cross-Validation (optional extension)** tunes `n_neighbors` honestly inside each of the 185 outer training folds (`GridSearchCV` with 5-fold `StratifiedKFold`), achieving **`79.5%`** accuracy (`88.1%` precision) and selecting `k = 11` when tuned on all countries—avoiding optimistic bias from picking `k` on the test predictions.
- **How sure the result is:** Leave-One-Out evaluates all `185` countries (unlike a single 37-country hold-out split), and Nested CV removes hyperparameter selection bias.
- **Limits:** `185` countries is a small sample size for ML, so each misclassified country shifts accuracy by ~`0.54` percentage points; some countries lack `2000–2004` tobacco or alcohol data and rely on pipeline median imputation; and the binary `4.0`-year threshold treats a `3.9`-year gain and a `4.1`-year gain as opposite classes.
