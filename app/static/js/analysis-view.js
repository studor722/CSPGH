// DOM & Plotly rendering helpers for the /analysis page.

const PLOT_CONFIG = {
    responsive: true,
    displaylogo: false,
};

function adaptedLayout(layout) {
    const isDark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
    if (isDark) {
        return layout;
    }
    return {
        ...layout,
        plot_bgcolor: "rgba(241, 245, 249, 0.7)",
        font: { ...(layout.font || {}), color: "#1d1d1f" },
        xaxis: { ...(layout.xaxis || {}), gridcolor: "rgba(15, 23, 42, 0.08)" },
        yaxis: { ...(layout.yaxis || {}), gridcolor: "rgba(15, 23, 42, 0.08)" },
    };
}

export class AnalysisView {
    constructor(root) {
        this.root = root;
        this.panels = [...root.querySelectorAll("[data-analysis]")];
    }

    populateIndicators(indicators) {
        const selects = this.root.querySelectorAll("select[data-indicator-select]");
        for (const select of selects) {
            select.replaceChildren();
            if (select.dataset.allowEmpty === "true") {
                const noneOpt = document.createElement("option");
                noneOpt.value = "";
                noneOpt.textContent = "(none)";
                select.appendChild(noneOpt);
            }
            for (const ind of indicators) {
                const opt = document.createElement("option");
                opt.value = ind.code;
                opt.textContent = ind.name;
                select.appendChild(opt);
            }
            const defaultCode = select.dataset.default;
            if (defaultCode && [...select.options].some((o) => o.value === defaultCode)) {
                select.value = defaultCode;
            }
        }
    }

    formParams(panel) {
        const form = panel.querySelector("form");
        const params = new URLSearchParams();
        for (const [key, value] of new FormData(form).entries()) {
            if (String(value).trim() !== "") {
                params.append(key, String(value).trim());
            }
        }
        return params;
    }

    showStatus(panel, message, { isError = false } = {}) {
        const statusEl = panel.querySelector("[data-status]");
        statusEl.textContent = message;
        statusEl.classList.toggle("is-error", isError);
    }

    showResult(panel, tableModel, figure) {
        this.showStatus(panel, tableModel.summary);
        const chartEl = panel.querySelector("[data-chart]");
        if (window.Plotly) {
            window.Plotly.react(chartEl, figure.data, adaptedLayout(figure.layout), PLOT_CONFIG);
        }

        const tableEl = panel.querySelector("[data-table]");
        tableEl.replaceChildren();

        const thead = document.createElement("thead");
        const headerRow = document.createElement("tr");
        for (const text of tableModel.headers) {
            const th = document.createElement("th");
            th.textContent = text;
            headerRow.appendChild(th);
        }
        thead.appendChild(headerRow);
        tableEl.appendChild(thead);

        const tbody = document.createElement("tbody");
        for (const row of tableModel.rows) {
            const tr = document.createElement("tr");
            for (const cell of row) {
                const td = document.createElement("td");
                td.textContent = cell;
                tr.appendChild(td);
            }
            tbody.appendChild(tr);
        }
        tableEl.appendChild(tbody);
    }

    clearResult(panel) {
        const chartEl = panel.querySelector("[data-chart]");
        if (window.Plotly && chartEl) {
            window.Plotly.purge(chartEl);
        }
        const tableEl = panel.querySelector("[data-table]");
        if (tableEl) {
            tableEl.replaceChildren();
        }
    }
}
