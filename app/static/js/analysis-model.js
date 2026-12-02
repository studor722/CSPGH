// Pure formatting and table-row builders for the statistical analysis page.

export function formatNumber(value, digits = 3) {
    if (value === null || value === undefined || Number.isNaN(value)) {
        return "—";
    }
    return Number(value).toFixed(digits);
}

export function formatPValue(pValue) {
    if (pValue === null || pValue === undefined || Number.isNaN(pValue)) {
        return "—";
    }
    return pValue < 0.001 ? "p < 0.001" : `p = ${Number(pValue).toFixed(3)}`;
}

export function formatSlope(slope) {
    return `${formatNumber(slope.value, 3)} (95% CI: ${formatNumber(slope.ci_low, 3)} to ${formatNumber(slope.ci_high, 3)})`;
}

export function relationshipTable(answer) {
    const rows = [
        ["Pearson r", `${formatNumber(answer.pearson_r, 3)} (${formatPValue(answer.pearson_p)})`],
        ["Spearman ρ", `${formatNumber(answer.spearman_rho, 3)} (${formatPValue(answer.spearman_p)})`],
        ["Slope of y on x", formatSlope(answer.slope)],
    ];
    if (answer.controlled_slope && answer.control_indicator) {
        const controlName = answer.control_log10
            ? `log10 ${answer.control_indicator.name}`
            : answer.control_indicator.name;
        rows.push([
            `Slope controlling for ${controlName}`,
            formatSlope(answer.controlled_slope),
        ]);
    }
    return {
        summary: `${answer.n} sovereign countries with complete data (${answer.first_year}–${answer.last_year}).`,
        headers: ["Statistic", "Value"],
        rows,
    };
}

export function groupComparisonTable(answer) {
    const groupHeader = answer.group_by === "income_group" ? "Income group" : "Region";
    return {
        summary: `${answer.test.name} = ${formatNumber(answer.test.statistic, 2)}, ${formatPValue(answer.test.p_value)} (${answer.first_year}–${answer.last_year}).`,
        headers: [groupHeader, "Countries", "Mean", "Median"],
        rows: answer.groups.map((g) => [
            g.group,
            String(g.n),
            formatNumber(g.mean, 2),
            formatNumber(g.median, 2),
        ]),
    };
}
