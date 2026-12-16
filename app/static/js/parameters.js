// Shared dynamic parameter input builder and reader for ML pages.

export function renderParameterInputs(container, algorithm, prefix = "param") {
    container.replaceChildren();
    for (const spec of algorithm.parameters || []) {
        const field = document.createElement("div");
        field.className = "ml-field";

        const label = document.createElement("label");
        label.htmlFor = `${prefix}-${spec.name}`;
        label.textContent = spec.label;
        field.appendChild(label);

        let input;
        if (spec.kind === "choice") {
            input = document.createElement("select");
            for (const choice of spec.choices || []) {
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
        input.id = `${prefix}-${spec.name}`;
        input.name = spec.name;
        field.appendChild(input);

        if (spec.help) {
            const help = document.createElement("small");
            help.className = "ml-help";
            help.textContent = spec.help;
            field.appendChild(help);
        }
        container.appendChild(field);
    }
}

export function readParameterValues(container, algorithm, prefix = "param") {
    const values = {};
    for (const spec of algorithm.parameters || []) {
        const el = container.querySelector(`#${prefix}-${spec.name}`);
        if (!el) {
            continue;
        }
        if (spec.kind === "choice") {
            values[spec.name] = el.value;
            continue;
        }
        const num = Number(el.value);
        if (!Number.isFinite(num)) {
            throw new Error(`${spec.label} must be a valid number.`);
        }
        if (spec.kind === "int" && !Number.isInteger(num)) {
            throw new Error(`${spec.label} must be a whole number.`);
        }
        if (spec.minimum !== null && spec.minimum !== undefined && num < spec.minimum) {
            throw new Error(`${spec.label} must be at least ${spec.minimum}.`);
        }
        if (spec.maximum !== null && spec.maximum !== undefined && num > spec.maximum) {
            throw new Error(`${spec.label} must be at most ${spec.maximum}.`);
        }
        values[spec.name] = num;
    }
    return values;
}
