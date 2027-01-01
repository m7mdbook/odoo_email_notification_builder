import { expect, test, describe, waitFor } from "@odoo/hoot";
import { defineMailModels } from "@mail/../tests/mail_test_helpers";
import { IrUiView, ResCompany } from "@mass_mailing/../tests/mass_mailing_test_helpers";
import { MassMailingHtmlField } from "@mass_mailing/fields/html_field/mass_mailing_html_field";
import { MassMailingIframe } from "@mass_mailing/iframe/mass_mailing_iframe";
import { ThemeSelectorIframe } from "@mass_mailing/themes/theme_selector/theme_selector_iframe";
import {
    SystemEmailHtmlField,
    SystemThemeSelectorIframe,
} from "@email_notification_builder/js/system_email_html";
import { registry } from "@web/core/registry";
import { patch } from "@web/core/utils/patch";
import { clickSave, contains, defineModels, fields, models, mountView, onRpc } from "@web/../tests/web_test_helpers";

class Draft extends models.Model {
    _name = "email.template.builder.draft";
    body_arch = fields.Html();
    body_html = fields.Html();
    mailing_model_id = fields.Many2one({ relation: "ir.model" });
    mailing_model_real = fields.Char();
    state = fields.Selection({ selection: [["draft", "Draft"], ["applied", "Applied"]] });

    _records = [
        { id: 1, mailing_model_id: 1, mailing_model_real: "res.partner", state: "draft" },
        { id: 2, mailing_model_id: 1, mailing_model_real: "res.partner", state: "applied",
            body_arch: '<div class="o_layout o_default_theme"><p>Applied design</p></div>',
            body_html: '<p>Applied design</p>' },
    ];
}

class IrModel extends models.Model {
    _name = "ir.model";
    name = fields.Char();
    model = fields.Char();
    _records = [{ id: 1, name: "Contact", model: "res.partner" }];
}

class Mailing extends models.Model {
    _name = "mailing.mailing";
    action_fetch_templates() {
        throw new Error("System email drafts must not fetch marketing templates");
    }
}

defineMailModels();
defineModels([Draft, IrModel, IrUiView, Mailing, ResCompany]);

const arch = `<form>
    <field name="mailing_model_id" invisible="1"/>
    <field name="mailing_model_real" invisible="1"/>
    <field name="state" invisible="1"/>
    <field name="body_html" invisible="1"/>
    <field name="body_arch" widget="system_email_builder_html" readonly="state != 'draft'"
        options="{'inline_field': 'body_html', 'dynamic_placeholder': true,
                  'dynamic_placeholder_model_reference_field': 'mailing_model_real'}"/>
</form>`;

describe.current.tags("desktop");

test("custom widget leaves the source marketing widget and selector unchanged", async () => {
    const nativeField = registry.category("fields").get("mass_mailing_html");
    const systemField = registry.category("fields").get("system_email_builder_html");
    expect(nativeField.component).toBe(MassMailingHtmlField);
    expect(nativeField.component.components.ThemeSelectorIframe).toBe(ThemeSelectorIframe);
    expect(systemField.component).toBe(SystemEmailHtmlField);
    expect(systemField.component.components.ThemeSelectorIframe).toBe(SystemThemeSelectorIframe);
    expect(await SystemThemeSelectorIframe.prototype.fetchTemplateThemes()).toEqual([]);
});

test("saved blank system draft opens built-in themes without marketing templates", async () => {
    // Real native components and template selection; mock only iframe styles.
    patch(MassMailingIframe.prototype, {
        loadIframeAssets() {
            return {
                "mass_mailing.assets_iframe_style": { toggle() {} },
                "mass_mailing.assets_inside_basic_editor_iframe": { toggle() {} },
                "mass_mailing.assets_inside_builder_iframe": { toggle() {} },
            };
        },
    });
    patch(ThemeSelectorIframe.prototype, { async loadIframeAssets() {} });
    onRpc("action_fetch_templates", () => {
        throw new Error("System email drafts must not fetch marketing templates");
    });
    onRpc("web_save", ({ args }) => {
        expect(args[1].body_arch).toMatch(/^<div/);
        expect(args[1].body_html).toMatch(/^<table/);
        expect.step("saved native arch and inline HTML");
    });
    await mountView({ type: "form", resModel: "email.template.builder.draft", resId: 1, arch });
    await waitFor(".o_mass_mailing_theme_selector_iframe_container iframe:not([hidden])", { timeout: 5000 });
    await waitFor(":iframe .o_mailing_template_preview_wrapper [data-name='empty']", { timeout: 5000 });
    expect(":iframe .o_mailing_template_preview_wrapper .o_mail_template_preview").toHaveCount(0);
    expect(":iframe .o_mail_theme_selector .o_banner").toHaveCount(0);
    await contains(":iframe .o_mailing_template_preview_wrapper [data-name='empty']").click();
    await waitFor(".o_mass_mailing_iframe_wrapper iframe:not(.d-none)", { timeout: 5000 });
    expect(await waitFor(":iframe .o_layout", { timeout: 5000 })).toHaveClass("o_empty_theme");
    await clickSave();
    await expect.waitForSteps(["saved native arch and inline HTML"]);
});

test("applied system design does not show the gallery", async () => {
    patch(MassMailingIframe.prototype, {
        loadIframeAssets() {
            return {
                "mass_mailing.assets_iframe_style": { toggle() {} },
                "mass_mailing.assets_inside_basic_editor_iframe": { toggle() {} },
                "mass_mailing.assets_inside_builder_iframe": { toggle() {} },
            };
        },
    });
    await mountView({ type: "form", resModel: "email.template.builder.draft", resId: 2, arch });
    await waitFor(":iframe .o_mass_mailing_value", { timeout: 5000 });
    expect(".o_mass_mailing_theme_selector_iframe_container").toHaveCount(0);
    expect(":iframe .o_mass_mailing_value.o_readonly").toHaveCount(1);
});
