// Pure model helpers for the /forecast page (no DOM, no fetch).

export const DEFAULTS = {
    indicatorCode: "OWID_LIFE_EXPECTANCY",
    countryIso3: "ROU",
    algorithm: "forest",
    lags: 3,
};

export function formatNumber(value, digits = 3) {
    if (value === null || value === undefined || Number.isNaN(Number(value))) {
        return "\u2014";
    }
    return Number(value).toFixed(digits);
}

export function metricRows(result) {
    const unit = result.indicator?.unit ? ` (${result.indicator.unit})` : "";
    return [
        {
            metric: `MAE${unit}`,
            model: formatNumber(result.model_metrics.mae, 3),
            naive: formatNumber(result.naive_metrics.mae, 3),
        },
        {
            metric: `RMSE${unit}`,
            model: formatNumber(result.model_metrics.rmse, 3),
            naive: formatNumber(result.naive_metrics.rmse, 3),
        },
        {
            metric: "R\u00b2",
            model: formatNumber(result.model_metrics.r2, 4),
            naive: formatNumber(result.naive_metrics.r2, 4),
        },
    ];
}

export function verdictText(result) {
    const unit = result.indicator?.unit ? ` ${result.indicator.unit}` : "";
    const modelMae = result.model_metrics.mae;
    const naiveMae = result.naive_metrics.mae;
    if (result.algorithm_key === "naive") {
        return `Naive baseline MAE on ${result.test_year}: ${modelMae.toFixed(3)}${unit}.`;
    }
    const diff = naiveMae - modelMae;
    if (diff > 0) {
        return `${result.algorithm_label} beats the naive forecast by ${diff.toFixed(3)}${unit} of MAE (${modelMae.toFixed(3)} vs. ${naiveMae.toFixed(3)}).`;
    }
    if (diff < 0) {
        return `${result.algorithm_label} does not beat the naive forecast on ${result.test_year} (MAE ${modelMae.toFixed(3)} vs. ${naiveMae.toFixed(3)}${unit}).`;
    }
    return `${result.algorithm_label} ties the naive forecast on ${result.test_year} (MAE ${modelMae.toFixed(3)}${unit}).`;
}
