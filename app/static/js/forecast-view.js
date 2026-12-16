// DOM and Plotly view helpers for the /forecast page.

import { populateSelect, setStatus } from "./dom.js";
import { formatNumber, metricRows, verdictText } from "./forecast-model.js";
import { readParameterValues, renderParameterInputs } from "./parameters.js";

const PLOT_CONFIG = {
    responsive: true,
    displaylogo: false,
};

export class ForecastView {
    constructor(root = document) {
        this.root = root;
        this.form = root.getElementById("forecast-form");
        this.indicatorSelect = root.getElementById("forecast-indicator");
        this.countrySelect = root.getElementById("forecast-country");
        this.algorithmSelect = root.getElementById("forecast-algorithm");
        this.algorithmDesc = root.getElementById("forecast-algorithm-desc");
        this.lagsInput = root.getElementById("forecast-lags");
        this.paramsContainer = root.getElementById("forecast-params");
        this.explainCheckbox = root.getElementById("forecast-explain");
        this.runButton = root.getElementById("forecast-run-btn");
        this.statusEl = root.getElementById("forecast-status");
        this.resultSection = root.getElementById("forecast-result");
        this.headlineEl = root.getElementById("forecast-headline");
        this.verdictEl = root.getElementById("forecast-verdict");
        this.metricsTable = root.getElementById("forecast-metrics-table");
        this.chartEl = root.getElementById("forecast-chart");
        this.shapSection = root.getElementById("forecast-shap-section");
        this.importanceChartEl = root.getElementById("forecast-importance-chart");
        this.waterfallChartEl = root.getElementById("forecast-waterfall-chart");
    }

    populateIndicators(indicators, defaultCode) {
        populateSelect(
            this.indicatorSelect,
            indicators,
            (item) => item.code,
            (item) => `${item.name} (${item.code})`,
            defaultCode
        );
    }

    populateCountries(countries, defaultIso3) {
        populateSelect(
            this.countrySelect,
            countries,
            (item) => item.iso3,
            (item) => `${item.name} (${item.iso3})`,
            defaultIso3
        );
    }

    populateAlgorithms(algorithms, defaultKey) {
        populateSelect(
            this.algorithmSelect,
            algorithms,
            (item) => item.key,
            (item) => item.label,
            defaultKey
        );
    }

    renderParameters(algorithm) {
        this.algorithmDesc.textContent = algorithm.description || "";
        this.explainCheckbox.disabled = !algorithm.explainable;
        if (!algorithm.explainable) {
            this.explainCheckbox.checked = false;
        }
        renderParameterInputs(this.paramsContainer, algorithm, "forecast-param");
    }

    readParameters(algorithm) {
        return readParameterValues(this.paramsContainer, algorithm, "forecast-param");
    }

    showStatus(message, options = {}) {
        setStatus(this.statusEl, message, options);
    }

    setBusy(isBusy) {
        this.runButton.disabled = isBusy;
    }

    renderResult(result) {
        this.resultSection.hidden = false;
        const unit = result.indicator.unit ? ` ${result.indicator.unit}` : "";
        this.headlineEl.textContent =
            `${result.country_name} (${result.next_year.year}): ` +
            `${formatNumber(result.next_year.predicted, 2)}${unit} ` +
            `(naive: ${formatNumber(result.next_year.naive, 2)}${unit}) · ` +
            `trained on ${result.n_train} rows, tested on ${result.n_test} countries in ${result.test_year} (${result.duration_ms} ms)`;
        this.verdictEl.textContent = verdictText(result);

        this.metricsTable.replaceChildren();
        const thead = document.createElement("thead");
        const headRow = document.createElement("tr");
        for (const text of ["Metric", result.algorithm_label, "Naive (last year)"]) {
            const th = document.createElement("th");
            th.textContent = text;
            headRow.appendChild(th);
        }
        thead.appendChild(headRow);

        const tbody = document.createElement("tbody");
        for (const row of metricRows(result)) {
            const tr = document.createElement("tr");
            for (const cellText of [row.metric, row.model, row.naive]) {
                const td = document.createElement("td");
                td.textContent = cellText;
                tr.appendChild(td);
            }
            tbody.appendChild(tr);
        }
        this.metricsTable.append(thead, tbody);

        if (window.Plotly) {
            window.Plotly.newPlot(
                this.chartEl,
                result.figure.data,
                result.figure.layout,
                PLOT_CONFIG
            );
            if (result.explanation) {
                this.shapSection.hidden = false;
                window.Plotly.newPlot(
                    this.importanceChartEl,
                    result.explanation.importance_figure.data,
                    result.explanation.importance_figure.layout,
                    PLOT_CONFIG
                );
                window.Plotly.newPlot(
                    this.waterfallChartEl,
                    result.explanation.waterfall_figure.data,
                    result.explanation.waterfall_figure.layout,
                    PLOT_CONFIG
                );
            } else {
                this.shapSection.hidden = true;
            }
        }
    }
}
