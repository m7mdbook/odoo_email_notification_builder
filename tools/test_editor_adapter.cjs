// Standalone regression tests: exercise our adapter with explicit test doubles.
// This is not OWL or real Odoo runtime acceptance. See the actual HOOT tests.
const { readFileSync } = require("node:fs");
const { resolve } = require("node:path");
const vm = require("node:vm");
const { test } = require("node:test");
const assert = require("node:assert/strict");

function loadAdapter() {
    class ThemeSelectorIframe {
        async fetchTemplateThemes() {
            throw new Error("Original marketing fetch called");
        }
    }
    const configure = () => {};
    class MassMailingHtmlField {
        static components = { ThemeSelectorIframe, OtherNativeComponent: {} };
        setup() {
            this.nativeSetupRan = true;
        }
        getThemeSelectorConfig() {
            return { setThemeHTML: configure, filterTemplates: true, isTemplate: false, mailingModelId: 1 };
        }
    }
    const nativeDefinition = { component: MassMailingHtmlField, extractProps: () => {} };
    const fields = new Map([["mass_mailing_html", nativeDefinition]]);
    const registry = { category(name) {
        assert.equal(name, "fields");
        return { add(key, value) {
            assert.ok(!fields.has(key), "No replacement of native registry entries");
            fields.set(key, value);
        } };
    } };
    const path = resolve(__dirname, "../email_notification_builder/static/src/js/system_email_html.js");
    const source = readFileSync(path, "utf8")
        .replace(/^import\s+[\s\S]*?\s+from\s+"[^"]+";\s*/gm, "")
        .replace(/^export class /gm, "class ");
    vm.runInNewContext(source, {
        registry, MassMailingHtmlField, massMailingHtmlField: nativeDefinition,
        ThemeSelectorIframe,
    }, { filename: path });
    return { nativeDefinition, fields, configure, ThemeSelectorIframe };
}

test("field registry remains isolated", () => {
    const { nativeDefinition, fields, ThemeSelectorIframe } = loadAdapter();
    const system = fields.get("system_email_builder_html");
    assert.equal(fields.get("mass_mailing_html"), nativeDefinition);
    assert.equal(nativeDefinition.component.components.ThemeSelectorIframe, ThemeSelectorIframe);
    assert.notEqual(system.component.components.ThemeSelectorIframe, ThemeSelectorIframe);
    assert.equal(system.extractProps, nativeDefinition.extractProps);
    assert.equal(system.component.components.OtherNativeComponent, nativeDefinition.component.components.OtherNativeComponent);
});

test("custom iframe never fetches marketing templates", async () => {
    const { fields } = loadAdapter();
    const Selector = fields.get("system_email_builder_html").component.components.ThemeSelectorIframe;
    const values = await new Selector().fetchTemplateThemes(true, 1);
    assert.equal(values.length, 0);
    await assert.rejects(new (fields.get("mass_mailing_html").component.components.ThemeSelectorIframe)().fetchTemplateThemes(),
        /Original marketing fetch called/);
});

test("native setup is inherited, not repeated", () => {
    const { fields, nativeDefinition } = loadAdapter();
    const Field = fields.get("system_email_builder_html").component;
    assert.equal(Field.prototype.setup, nativeDefinition.component.prototype.setup);
    const field = new Field();
    field.setup();
    assert.equal(field.nativeSetupRan, true);
});

test("gallery config preserves native callbacks and hides marketing tip only in our widget", () => {
    const { fields, configure, nativeDefinition } = loadAdapter();
    const Field = fields.get("system_email_builder_html").component;
    const config = new Field().getThemeSelectorConfig();
    assert.equal(config.isTemplate, true);
    assert.equal(config.setThemeHTML, configure);
    assert.equal(config.mailingModelId, 1);
    assert.equal(config.filterTemplates, true);
    assert.equal(new nativeDefinition.component().getThemeSelectorConfig().isTemplate, false);
});
