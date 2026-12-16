// Shared DOM helper utilities for client-side rendered pages.

export function populateSelect(selectEl, items, getValue, getLabel, preferredValue = null) {
    selectEl.replaceChildren();
    let matched = false;
    for (const item of items) {
        const value = String(getValue(item));
        const opt = document.createElement("option");
        opt.value = value;
        opt.textContent = String(getLabel(item));
        if (preferredValue !== null && value === String(preferredValue)) {
            opt.selected = true;
            matched = true;
        }
        selectEl.appendChild(opt);
    }
    if (!matched && selectEl.options.length > 0) {
        selectEl.options[0].selected = true;
    }
}

export function setStatus(el, message, { isError = false } = {}) {
    el.textContent = message;
    el.classList.toggle("status-error", isError);
}
