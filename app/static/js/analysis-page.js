// Page controller orchestrating all statistical analysis panels on /analysis.

import { fetchGroupComparison, fetchIndicators, fetchRelationship } from "./api-client.js";
import { groupComparisonTable, relationshipTable } from "./analysis-model.js";
import { AnalysisView } from "./analysis-view.js";

const ANALYSES = {
    relationship: {
        fetch: fetchRelationship,
        toTable: relationshipTable,
    },
    groups: {
        fetch: fetchGroupComparison,
        toTable: groupComparisonTable,
    },
};

class AnalysisPageController {
    constructor(view) {
        this.view = view;
    }

    async init() {
        try {
            const indicators = await fetchIndicators();
            this.view.populateIndicators(indicators);
        } catch (error) {
            for (const panel of this.view.panels) {
                this.view.showStatus(panel, `Failed to load indicators: ${error.message}`, {
                    isError: true,
                });
            }
            return;
        }

        for (const panel of this.view.panels) {
            const form = panel.querySelector("form");
            form.addEventListener("submit", (event) => {
                event.preventDefault();
                this.run(panel);
            });
            await this.run(panel);
        }
    }

    async run(panel) {
        const analysis = ANALYSES[panel.dataset.analysis];
        if (!analysis) {
            return;
        }
        this.view.showStatus(panel, "Computing…");
        try {
            const answer = await analysis.fetch(this.view.formParams(panel));
            this.view.showResult(panel, analysis.toTable(answer), answer.figure);
        } catch (error) {
            this.view.clearResult(panel);
            this.view.showStatus(panel, error.message, { isError: true });
        }
    }
}

document.addEventListener("DOMContentLoaded", () => {
    const view = new AnalysisView(document);
    const controller = new AnalysisPageController(view);
    controller.init();
});
