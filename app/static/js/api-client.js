// Data access module: the only browser module that calls fetch().
const API_ROOT = "/api";

export class ApiError extends Error {
    constructor(status, message) {
        super(message);
        this.name = "ApiError";
        this.status = status;
    }
}

async function errorDetail(response) {
    try {
        const body = await response.json();
        if (typeof body?.detail === "string") {
            return body.detail;
        }
    } catch {
        // Ignore non-JSON error bodies and fall back to status text.
    }
    return response.statusText || `HTTP ${response.status}`;
}

async function getJson(path, params = new URLSearchParams(), signal) {
    const query = params.toString();
    const url = query ? `${API_ROOT}${path}?${query}` : `${API_ROOT}${path}`;
    const response = await fetch(url, {
        headers: { Accept: "application/json" },
        signal,
    });
    if (!response.ok) {
        throw new ApiError(response.status, await errorDetail(response));
    }
    return response.json();
}

export function fetchIndicators(signal) {
    return getJson("/indicators", new URLSearchParams(), signal);
}

export function fetchRegions(signal) {
    return getJson("/regions", new URLSearchParams(), signal);
}

export function fetchCountries(region, signal) {
    const params = new URLSearchParams();
    if (region) {
        params.set("region", region);
    }
    return getJson("/countries", params, signal);
}

export function fetchPeriodAverages(query, signal) {
    const params = new URLSearchParams({
        first_year: String(query.firstYear),
        last_year: String(query.lastYear),
        period_years: String(query.periodYears),
        sex: query.sex,
    });
    for (const iso3 of query.countryIso3s) {
        params.append("country", iso3);
    }
    const code = encodeURIComponent(query.indicatorCode);
    return getJson(`/indicators/${code}/period-averages`, params, signal);
}

async function postJson(path, body, signal) {
    const response = await fetch(`${API_ROOT}${path}`, {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            Accept: "application/json",
        },
        body: JSON.stringify(body),
        signal,
    });
    if (!response.ok) {
        throw new ApiError(response.status, await errorDetail(response));
    }
    return response.json();
}

export function fetchRelationship(params, signal) {
    return getJson("/analysis/relationship", params, signal);
}

export function fetchGroupComparison(params, signal) {
    return getJson("/analysis/group-comparison", params, signal);
}

export function fetchAlgorithms(signal) {
    return getJson("/ml/algorithms", new URLSearchParams(), signal);
}

export function evaluateClassification(payload, signal) {
    return postJson("/ml/classification/evaluations", payload, signal);
}

export function fetchRegressors(signal) {
    return getJson("/ml/regressors", new URLSearchParams(), signal);
}

export function evaluateForecast(payload, signal) {
    return postJson("/ml/forecast/evaluations", payload, signal);
}
