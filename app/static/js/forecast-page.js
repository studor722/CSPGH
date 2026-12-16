// Page controller for /forecast: loads specs/lookups and runs evaluations.

import {
    evaluateForecast,
    fetchCountries,
    fetchIndicators,
    fetchRegressors,
} from "./api-client.js";
import { DEFAULTS } from "./forecast-model.js";
import { ForecastView } from "./forecast-view.js";

class ForecastPage {
    constructor(view) {
        this.view = view;
        this.algorithms = [];
        this.pendingRequest = null;
    }

    selectedAlgorithm() {
        const key = this.view.algorithmSelect.value;
        return this.algorithms.find((alg) => alg.key === key) || this.algorithms[0];
    }

    async start() {
        this.view.showStatus("Loading indicators, countries, and regressors\u2026");
        try {
            const [indicators, countries, regressors] = await Promise.all([
                fetchIndicators(),
                fetchCountries(),
                fetchRegressors(),
            ]);
            this.algorithms = regressors;
            this.view.populateIndicators(indicators, DEFAULTS.indicatorCode);
            this.view.populateCountries(countries, DEFAULTS.countryIso3);
            this.view.populateAlgorithms(regressors, DEFAULTS.algorithm);
            this.view.lagsInput.value = String(DEFAULTS.lags);
            this.view.renderParameters(this.selectedAlgorithm());
            this.bindEvents();
            await this.runForecast();
        } catch (error) {
            this.view.showStatus(`Could not load forecast page: ${error.message}`, {
                isError: true,
            });
        }
    }

    bindEvents() {
        this.view.algorithmSelect.addEventListener("change", () => {
            this.view.renderParameters(this.selectedAlgorithm());
        });
        this.view.form.addEventListener("submit", (event) => {
            event.preventDefault();
            this.runForecast();
        });
    }

    async runForecast() {
        const alg = this.selectedAlgorithm();
        let parameters;
        try {
            parameters = this.view.readParameters(alg);
        } catch (error) {
            this.view.showStatus(error.message, { isError: true });
            return;
        }

        const lags = Number(this.view.lagsInput.value);
        if (!Number.isInteger(lags) || lags < 1 || lags > 5) {
            this.view.showStatus("Lags must be an integer between 1 and 5.", {
                isError: true,
            });
            return;
        }

        this.pendingRequest?.abort();
        const controller = new AbortController();
        this.pendingRequest = controller;

        this.view.setBusy(true);
        this.view.showStatus(`Training ${alg.label}\u2026`);
        try {
            const result = await evaluateForecast(
                {
                    indicator_code: this.view.indicatorSelect.value,
                    country_iso3: this.view.countrySelect.value,
                    algorithm: alg.key,
                    parameters,
                    lags,
                    explain: Boolean(this.view.explainCheckbox.checked && alg.explainable),
                },
                controller.signal
            );
            this.view.renderResult(result);
            this.view.showStatus(`Forecast ready (${result.duration_ms} ms).`);
        } catch (error) {
            if (error.name !== "AbortError") {
                this.view.showStatus(`Forecast failed: ${error.message}`, {
                    isError: true,
                });
            }
        } finally {
            this.view.setBusy(false);
        }
    }
}

const form = document.getElementById("forecast-form");
if (form) {
    new ForecastPage(new ForecastView(document)).start();
}
