import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

let extension;
const pending = [];
const api = { fetchApi: () => new Promise(resolve => pending.push(data =>
    resolve({ok: !data.error, json: async () => ({
        base_url: "http://127.0.0.1:11434", ...(Array.isArray(data) ? {models: data} : data),
    })}))) };
const app = { registerExtension(value) { extension = value; } };
const source = readFileSync(new URL("../web/live_search.js", import.meta.url), "utf8");
const warnings = [];
vm.runInNewContext(source.replace(/^import .*$/gm, ""), {
    api, app, console: {warn: (...args) => warnings.push(args)}, queueMicrotask,
    window: {prompt: () => "  my-manual:vision  "},
});
const ollama = "Ollama (Local)";
const catalog = {
    [ollama]: {},
    other: {t2t_models: ["text"], ti2t_models: ["vision"]},
};
class Loader {
    widgets = ["provider", "t2t_model", "ti2t_model", "base_url"].map(name => ({name, options: {}}));
    addWidget(type, name, value, callback) { return this.button = {name, callback}; }
    setDirtyCanvas() {}
}
extension.beforeRegisterNodeDef(Loader, {name: "LiveSearch_API_Loader",
    input: {required: {provider: [[], {live_search_models: catalog}]}}});
const node = new Loader();
node.onNodeCreated();
const [provider, text, vision, base] = node.widgets;
provider.value = ollama;
text.value = "saved:q4";
vision.value = "saved:vision";
base.value = "http://127.0.0.1:11434/v1";
node.onConfigure();
pending.shift()(["first", "saved:q4", "saved:vision"]);
await new Promise(setImmediate);
assert.equal(text.value, "saved:q4");
assert.equal(vision.value, "saved:vision");
assert.equal(vision.options.values.length, 3);
node.onConfigure();
provider.value = "other";
provider.callback();
pending.shift()(["stale"]);
await new Promise(setImmediate);
assert.equal(text.value, "text");
assert.equal(vision.value, "vision");
provider.value = ollama;
provider.callback();
pending.shift()(["installed:latest"]);
await new Promise(setImmediate);
assert.equal(text.value, "installed:latest");
assert.equal(vision.value, "installed:latest");
const filtered = {
    models: ["text", "dual", "embed", "unknown"],
    t2t_models: ["text", "dual"], ti2t_models: ["dual"],
    embedding_models: ["embed"], unknown_models: ["unknown"],
};
async function finish(data = filtered) {
    pending.shift()(data);
    await new Promise(setImmediate);
}
provider.callback();
await finish();
assert.deepEqual([...text.options.values], ["text", "dual"]);
assert.deepEqual([...vision.options.values], ["dual"]);
assert.equal(vision.value, "dual");
assert.match(node.button.name, /unverified/);
vision.value = "text";
text.value = "embed";
node.onConfigure();
await finish();
assert.equal(vision.value, "text");
assert.equal(text.value, "embed");
assert.ok(!vision.options.values.includes("text") && !text.options.values.includes("embed"));
assert.match(node.button.name, /Incompatible/);
vision.value = "my-custom:tag";
text.value = "unknown";
node.button.callback();
await finish();
assert.equal(vision.value, "my-custom:tag");
assert.equal(text.value, "unknown");
assert.match(node.button.name, /missing/);
base.value = "http://other.example:11434";
base.callback();
await finish();
assert.deepEqual([...vision.options.values], ["my-custom:tag"]);
assert.match(node.button.name, /Different host/);
base.value = "";
provider.callback();
await finish({...filtered, models: ["embed"], t2t_models: [], ti2t_models: [], unknown_models: []});
assert.equal(vision.value, "No VLM models available");
assert.equal(text.value, "No T2T models available");
const menu = [];
node.getExtraMenuOptions(null, menu);
menu.find(item => item.content === "Enter ti2t_model").callback();
await finish({error: "server offline"});
assert.equal(warnings.length, 1);
assert.match(node.button.name, /unavailable/);
assert.equal(vision.value, "my-manual:vision");
node.button.callback();
await finish(filtered);
assert.equal(vision.value, "my-manual:vision");
assert.equal(text.value, "text");
console.log("Dropdown restore, filtering, stale responses, refresh and provider switching passed.");
