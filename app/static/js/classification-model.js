// Pure state, formatting, setting-diffing, and comparison chart builder for /classification.

const MISSING = Symbol("missing");

export function formatPercent(value) {
    if (value === null || value === undefined || Number.isNaN(value)) {
        return "—";
    }
    return `${(Number(value) * 100).toFixed(1)}%`;
}

// Setting names whose value differs between the given runs: highlighted in the UI.
export function changedSettings(runs) {
    if (runs.length < 2) {
        return new Set();
    }
    const names = new Set(runs.flatMap((run) => Object.keys(run.settings)));
    return new Set(
        [...names].filter(
            (name) =>
                new Set(runs.map((run) => String(run.settings[name] ?? MISSING))).size > 1,
        ),
    );
}

export function flattenSettings(request, answer) {
    const flat = {
        algorithm: answer.algorithm_key,
        ...answer.parameters,
        threshold: answer.threshold,
        scale: answer.scale,
        imputer: answer.imputer_strategy,
        validation: answer.validation,
    };
    if (answer.validation === "holdout") {
        flat.test_size = request.test_size;
        flat.random_state = request.random_state;
        flat.stratify = request.stratify;
    }
    if (answer.validation === "nested") {
        flat.inner_folds = request.inner_folds;
        flat.scoring = request.scoring;
    }
    if (answer.best_parameters) {
        for (const [k, v] of Object.entries(answer.best_parameters)) {
            flat[`tuned_${k}`] = v;
        }
    }
    return flat;
}

export class RunHistory {
    constructor() {
        this.runs = [];
        this.nextId = 1;
    }

    add(request, answer) {
        const run = {
            id: this.nextId++,
            selected: true,
            label: `#${this.nextId - 1} ${answer.algorithm_key}`,
            settings: flattenSettings(request, answer),
            answer,
        };
        this.runs.push(run);
        return run;
    }

    toggle(id, selected) {
        const run = this.runs.find((r) => r.id === id);
        if (run) {
            run.selected = selected;
        }
    }

    selectedRuns() {
        return this.runs.filter((r) => r.selected);
    }
}

export function comparisonFigure(runs) {
    const metricKeys = [
        ["accuracy", "Accuracy"],
        ["sensitivity", "Sensitivity"],
        ["specificity", "Specificity"],
        ["precision", "Precision (PPV)"],
        ["npv", "NPV"],
    ];
    const isDark =
        window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;

    const data = runs.map((run) => ({
        type: "bar",
        name: run.label,
        x: metricKeys.map(([, label]) => label),
        y: metricKeys.map(([key]) => {
            const val = run.answer.metrics[key];
            return val === null || val === undefined ? 0 : Number((val * 100).toFixed(1));
        }),
        text: metricKeys.map(([key]) => formatPercent(run.answer.metrics[key])),
        textposition: "outside",
    }));

    const layout = {
        barmode: "group",
        paper_bgcolor: "rgba(0,0,0,0)",
        plot_bgcolor: isDark ? "rgba(15, 23, 42, 0.35)" : "rgba(241, 245, 249, 0.7)",
        font: {
            color: isDark ? "#e2e8f0" : "#1d1d1f",
            family: "system-ui, -apple-system, sans-serif",
        },
        yaxis: {
            title: "Score (%)",
            range: [0, 110],
            gridcolor: isDark ? "rgba(148, 163, 184, 0.15)" : "rgba(15, 23, 42, 0.08)",
        },
        margin: { l: 55, r: 20, t: 25, b: 55 },
        legend: { orientation: "h", y: -0.2 },
        height: 360,
    };

    return { data, layout };
}
