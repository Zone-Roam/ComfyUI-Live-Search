import { app } from "../../scripts/app.js";
import { api } from "../../scripts/api.js";

const ollama = "Ollama (Local)";
const refreshNode = Symbol("refreshLiveSearch");
const normalize = url => url.trim().replace(/\/+$/, "").replace(/\/(?:v1(?:\/chat\/completions)?|api(?:\/chat|\/tags|\/show)?)$/, "");

function setup(node, catalog) {
    const widget = name => node.widgets.find(w => w.name === name);
    const provider = widget("provider");
    const base = widget("base_url");
    const models = [widget("t2t_model"), widget("ti2t_model")];
    const empty = ["No T2T models available", "No VLM models available"];
    let generation = 0;
    const button = node.addWidget("button", "Refresh models", null, () => refresh(true),
        { serialize: false });
    function display(lists, preserve, label, incompatible = []) {
        models.forEach((model, i) => {
            const values = [...lists[i]];
            const saved = preserve && model.value && model.value !== empty[i];
            if (saved && !incompatible[i] && !values.includes(model.value)) {
                values.push(model.value);
            }
            if (!values.length) values.push(empty[i]);
            model.options.values = values;
            if (!saved && !values.includes(model.value)) model.value = values[0];
        });
        button.name = label;
        node.setDirtyCanvas(true, true);
    }
    async function refresh(preserve) {
        const current = ++generation;
        const config = catalog[provider.value];
        if (!config) return;
        if (provider.value !== ollama) {
            display([config.t2t_models, config.ti2t_models], preserve, "Refresh models");
            return;
        }
        if (!preserve) display([[], []], false, "Loading models…");
        button.name = "Loading models…";
        try {
            const response = await api.fetchApi("/live_search/ollama/models", { cache: "no-store" });
            const data = await response.json();
            if (current !== generation) return;
            if (!response.ok) throw new Error(data.error);
            if (base.value?.trim() && normalize(base.value) !== normalize(data.base_url)) {
                display([[], []], true, "Different host · enter tag via right-click");
                return;
            }
            // A running ComfyUI server may still have the older tags-only route.
            const lists = [data.t2t_models ?? data.models, data.ti2t_models ?? data.models];
            const unknown = data.unknown_models ?? [];
            const incompatible = models.map((m, i) => preserve && data.models.includes(m.value)
                && !unknown.includes(m.value) && !lists[i].includes(m.value));
            const missing = preserve && models.some((m, i) =>
                m.value && m.value !== empty[i] && !data.models.includes(m.value));
            let label = "Refresh Ollama models";
            if (!data.models.length) label = "No models · retry";
            else if (incompatible.some(Boolean)) label = "Incompatible saved model · refresh";
            else if (missing) label = "Saved tag missing · refresh";
            else if (unknown.length) label = unknown.length + " unverified · retry";
            else if (!lists[0].length && !lists[1].length) label = "No chat models · refresh";
            display(lists, preserve, label, incompatible);
        } catch (error) {
            if (current !== generation) return;
            console.warn("[LiveSearch]", error);
            display([[], []], true, "Ollama unavailable · retry");
        }
    }
    for (const w of [provider, base]) {
        const previous = w.callback;
        w.callback = function(...args) {
            previous?.apply(this, args);
            refresh(w === base);
        };
    }
    node[refreshNode] = refresh;
    queueMicrotask(() => { if (!generation) refresh(false); });
}

app.registerExtension({
    name: "ComfyUI.LiveSearch.ModelSelector",
    beforeRegisterNodeDef(type, data) {
        if (data.name !== "LiveSearch_API_Loader") return;
        const catalog = data.input.required.provider[1].live_search_models;
        const proto = type.prototype;
        const { onNodeCreated, onConfigure, getExtraMenuOptions } = proto;
        proto.onNodeCreated = function(...args) {
            const result = onNodeCreated?.apply(this, args);
            setup(this, catalog);
            return result;
        };
        proto.onConfigure = function(...args) {
            const result = onConfigure?.apply(this, args);
            this[refreshNode]?.(true);
            return result;
        };
        proto.getExtraMenuOptions = function(canvas, options) {
            const result = getExtraMenuOptions?.call(this, canvas, options);
            for (const name of ["t2t_model", "ti2t_model"]) {
                const w = this.widgets.find(item => item.name === name);
                options.push({ content: "Enter " + name, callback: () => {
                    const tag = window.prompt("Exact model name or tag", w.value)?.trim();
                    if (tag) {
                        w.value = tag;
                        this[refreshNode](true);
                    }
                }});
            }
            return result;
        };
    },
});
