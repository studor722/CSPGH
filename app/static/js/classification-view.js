// DOM and Plotly view helpers for the /classification page.

import { changedSettings, comparisonFigure, formatPercent } from "./classification-model.js";

const PLOT_CONFIG = {
    responsive: true,
    displaylogo: false,
};

export class ClassificationView {
    constructor(root) {
        this.root = root;
        this.form = root.getElementById("classification-form");
        this.algorithmSelect = root.getElementById("ml-algorithm");
        this.algorithmDesc = root.getElementById("ml-algorithm-desc");
        this.paramsContainer = root.getElementById("ml-params");
        this.validationSelect = root.getElementById("ml-validation");
        this.tuningValuesInput = root.getElementById("ml-tuning-values");
        this.tuningHelp = root.getElementById("ml-tuning-help");
        this.runButton = root.getElementById("ml-run-btn");
        this.statusEl = root.getElementById("ml-status");
        this.lastRunSection = root.getElementById("ml-last-run");
        this.lastSummary = root.getElementById("ml-last-summary");
        this.confusionTable = root.getElementById("ml-confusion-table");
        this.metricsTable = root.getElementById("ml-metrics-table");
        this.misclassifiedSummary = root.getElementById("ml-misclassified-summary");
        this.misclassifiedList = root.getElementById("ml-misclassified-list");
        this.historySection = root.getElementById("ml-history-section");
        this.runsTable = root.getElementById("ml-runs-table");
        this.comparisonChart = root.getElementById("ml-comparison-chart");
    }

    populateAlgorithms(algorithms) {
        this.algorithmSelect.replaceChildren();
        for (const alg of algorithms) {
            const opt = document.createElement("option");
            opt.value = alg.key;
            opt.textContent = alg.label;
            this.algorithmSelect.appendChild(opt);
        }
    }

    renderParameters(algorithm) {
        this.algorithmDesc.textContent = algorithm.description || "";
        this.paramsContainer.replaceChildren();

        for (const spec of algorithm.parameters) {
            const field = document.createElement("div");
            field.className = "ml-field";

            const label = document.createElement("label");
            label.htmlFor = `param-${spec.name}`;
            label.textContent = spec.label;
            field.appendChild(label);

            let input;
            if (spec.kind === "choice") {
                input = document.createElement("select");
                for (const choice of spec.choices) {
                    const opt = document.createElement("option");
                    opt.value = choice;
                    opt.textContent = choice;
                    if (String(choice) === String(spec.default)) {
                        opt.selected = true;
                    }
                    input.appendChild(opt);
                }
            } else {
                input = document.createElement("input");
                input.type = "number";
                input.step = spec.kind === "int" ? "1" : "any";
                if (spec.minimum !== null && spec.minimum !== undefined) {
                    input.min = String(spec.minimum);
                }
                if (spec.maximum !== null && spec.maximum !== undefined) {
                    input.max = String(spec.maximum);
                }
                input.value = String(spec.default);
            }
            input.id = `param-${spec.name}`;
            input.dataset.paramName = spec.name;
            input.dataset.paramKind = spec.kind;
            field.appendChild(input);

            if (spec.help) {
                const help = document.createElement("small");
                help.textContent = spec.help;
                field.appendChild(help);
            }
            this.paramsContainer.appendChild(field);
        }

        if (this.tuningValuesInput) {
            if (algorithm.tuned_parameter) {
                this.tuningValuesInput.value = algorithm.default_tuning_values.join(", ");
                this.tuningHelp.textContent = `Tunes ${algorithm.tuned_parameter} inside each outer training fold`;
            } else {
                this.tuningValuesInput.value = "";
                this.tuningHelp.textContent = "This algorithm has no tunable parameter";
            }
        }
    }

    syncValidationVisibility() {
        const method = this.validationSelect.value;
        for (const el of this.form.querySelectorAll("[data-holdout-only]")) {
            el.classList.toggle("is-hidden", method !== "holdout");
        }
        for (const el of this.form.querySelectorAll("[data-nested-only]")) {
            el.classList.toggle("is-hidden", method !== "nested");
        }
    }

    readRequest() {
        const parameters = {};
        for (const input of this.paramsContainer.querySelectorAll("[data-param-name]")) {
            const name = input.dataset.paramName;
            const kind = input.dataset.paramKind;
            if (kind === "int") {
                parameters[name] = Number.parseInt(input.value, 10);
            } else if (kind === "float") {
                parameters[name] = Number.parseFloat(input.value);
            } else {
                parameters[name] = input.value;
            }
        }

        const rawTuning = this.tuningValuesInput ? this.tuningValuesInput.value.trim() : "";
        const tuningValues = rawTuning
            ? rawTuning
                  .split(",")
                  .map((part) => Number(part.trim()))
                  .filter((num) => !Number.isNaN(num))
            : [];

        return {
            algorithm: this.algorithmSelect.value,
            parameters,
            threshold: Number.parseFloat(this.root.getElementById("ml-threshold").value),
            imputer_strategy: this.root.getElementById("ml-imputer").value,
            scale: this.root.getElementById("ml-scale").checked,
            validation: this.validationSelect.value,
            test_size: Number.parseFloat(this.root.getElementById("ml-test-size").value),
            random_state: Number.parseInt(
                this.root.getElementById("ml-random-state").value,
                10,
            ),
            stratify: this.root.getElementById("ml-stratify").checked,
            inner_folds: Number.parseInt(
                this.root.getElementById("ml-inner-folds").value,
                10,
            ),
            scoring: this.root.getElementById("ml-scoring").value,
            tuning_values: tuningValues,
        };
    }

    setBusy(busy, message = "") {
        this.runButton.disabled = busy;
        this.showStatus(message);
    }

    showStatus(message, { isError = false } = {}) {
        this.statusEl.textContent = message;
        this.statusEl.classList.toggle("is-error", isError);
    }

    renderLastRun(answer) {
        this.lastRunSection.classList.remove("is-hidden");
        let summary = `${answer.n_evaluated} countries evaluated of ${answer.n_total} (${answer.n_positive} gained ≥ ${answer.threshold} years) · ${answer.duration_ms} ms`;
        if (answer.best_parameters) {
            const tuned = Object.entries(answer.best_parameters)
                .map(([k, v]) => `${k}=${v}`)
                .join(", ");
            summary += ` · Tuned on all countries: ${tuned}`;
        }
        this.lastSummary.textContent = summary;

        const m = answer.metrics;
        this.confusionTable.innerHTML = `
            <thead>
                <tr><th></th><th>Predicted gained</th><th>Predicted did not gain</th></tr>
            </thead>
            <tbody>
                <tr><th>Actually gained</th><td class="cm-good">TP ${m.tp}</td><td class="cm-bad">FN ${m.fn}</td></tr>
                <tr><th>Actually did not gain</th><td class="cm-bad">FP ${m.fp}</td><td class="cm-good">TN ${m.tn}</td></tr>
            </tbody>
        `;

        const metricRows = [
            ["Accuracy", formatPercent(m.accuracy)],
            ["Sensitivity (Recall)", formatPercent(m.sensitivity)],
            ["Specificity", formatPercent(m.specificity)],
            ["Precision (PPV)", formatPercent(m.precision)],
            ["NPV", formatPercent(m.npv)],
        ];
        this.metricsTable.replaceChildren();
        const thead = document.createElement("thead");
        thead.innerHTML = '<tr><th>Metric</th><th class="num">Value</th></tr>';
        this.metricsTable.appendChild(thead);
        const tbody = document.createElement("tbody");
        for (const [label, val] of metricRows) {
            const tr = document.createElement("tr");
            tr.innerHTML = `<td>${label}</td><td class="num">${val}</td>`;
            tbody.appendChild(tr);
        }
        this.metricsTable.appendChild(tbody);

        this.misclassifiedSummary.textContent = `Misclassified countries (${answer.misclassified.length})`;
        this.misclassifiedList.replaceChildren();
        for (const item of answer.misclassified) {
            const li = document.createElement("li");
            const actualText = item.actual === 1 ? "gained" : "did not gain";
            const predText = item.predicted === 1 ? "gained" : "did not gain";
            li.textContent = `${item.country_name} (${item.country_iso3}): actual ${actualText}, predicted ${predText}`;
            this.misclassifiedList.appendChild(li);
        }
    }

    renderHistory(history, onToggle) {
        if (history.runs.length === 0) {
            this.historySection.classList.add("is-hidden");
            return;
        }
        this.historySection.classList.remove("is-hidden");
        const selected = history.selectedRuns();
        const changed = changedSettings(selected);

        this.runsTable.replaceChildren();
        const thead = document.createElement("thead");
        thead.innerHTML = `
            <tr>
                <th></th>
                <th>Run</th>
                <th>Settings</th>
                <th class="num">Accuracy</th>
                <th class="num">Sensitivity</th>
                <th class="num">Specificity</th>
                <th class="num">Precision</th>
                <th class="num">NPV</th>
            </tr>
        `;
        this.runsTable.appendChild(thead);

        const tbody = document.createElement("tbody");
        for (const run of history.runs) {
            const tr = document.createElement("tr");

            const checkTd = document.createElement("td");
            const checkbox = document.createElement("input");
            checkbox.type = "checkbox";
            checkbox.checked = run.selected;
            checkbox.addEventListener("change", () => onToggle(run.id, checkbox.checked));
            checkTd.appendChild(checkbox);
            tr.appendChild(checkTd);

            const idTd = document.createElement("td");
            idTd.textContent = `#${run.id}`;
            tr.appendChild(idTd);

            const settingsTd = document.createElement("td");
            for (const [k, v] of Object.entries(run.settings)) {
                const span = document.createElement("span");
                span.className = "setting-token";
                if (changed.has(k)) {
                    span.classList.add("is-changed");
                }
                span.textContent = `${k}=${v}`;
                settingsTd.appendChild(span);
            }
            tr.appendChild(settingsTd);

            const m = run.answer.metrics;
            for (const val of [m.accuracy, m.sensitivity, m.specificity, m.precision, m.npv]) {
                const td = document.createElement("td");
                td.className = "num";
                td.textContent = formatPercent(val);
                tr.appendChild(td);
            }
            tbody.appendChild(tr);
        }
        this.runsTable.appendChild(tbody);

        if (window.Plotly) {
            if (selected.length === 0) {
                window.Plotly.purge(this.comparisonChart);
            } else {
                const fig = comparisonFigure(selected);
                window.Plotly.react(this.comparisonChart, fig.data, fig.layout, PLOT_CONFIG);
            }
        }
    }
}
