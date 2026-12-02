// Page controller for /classification: loads algorithm specs and compares runs.

import { evaluateClassification, fetchAlgorithms } from "./api-client.js";
import { RunHistory } from "./classification-model.js";
import { ClassificationView } from "./classification-view.js";

class ClassificationPageController {
    constructor(view) {
        this.view = view;
        this.algorithms = [];
        this.history = new RunHistory();
    }

    async init() {
        try {
            this.algorithms = await fetchAlgorithms();
        } catch (error) {
            this.view.showStatus(`Failed to load algorithms: ${error.message}`, {
                isError: true,
            });
            return;
        }

        this.view.populateAlgorithms(this.algorithms);
        this.onAlgorithmChange();
        this.view.syncValidationVisibility();

        this.view.algorithmSelect.addEventListener("change", () =>
            this.onAlgorithmChange(),
        );
        this.view.validationSelect.addEventListener("change", () =>
            this.view.syncValidationVisibility(),
        );
        this.view.form.addEventListener("submit", (event) => {
            event.preventDefault();
            this.runEvaluation();
        });
    }

    onAlgorithmChange() {
        const key = this.view.algorithmSelect.value;
        const algorithm = this.algorithms.find((a) => a.key === key);
        if (algorithm) {
            this.view.renderParameters(algorithm);
        }
    }

    async runEvaluation() {
        const request = this.view.readRequest();
        this.view.setBusy(true, "Evaluating model…");
        try {
            const answer = await evaluateClassification(request);
            this.view.renderLastRun(answer);
            this.history.add(request, answer);
            this.refreshHistory();
            this.view.setBusy(false, "");
        } catch (error) {
            this.view.setBusy(false, "");
            this.view.showStatus(error.message, { isError: true });
        }
    }

    refreshHistory() {
        this.view.renderHistory(this.history, (id, selected) => {
            this.history.toggle(id, selected);
            this.refreshHistory();
        });
    }
}

document.addEventListener("DOMContentLoaded", () => {
    const view = new ClassificationView(document);
    const controller = new ClassificationPageController(view);
    controller.init();
});
