/** @odoo-module **/
import { registry } from "@web/core/registry";
import {
    MassMailingHtmlField,
    massMailingHtmlField,
} from "@mass_mailing/fields/html_field/mass_mailing_html_field";
import { ThemeSelectorIframe } from "@mass_mailing/themes/theme_selector/theme_selector_iframe";

// Odoo 20 loads the user's marketing templates through ThemeSelectorIframe,
// not ThemeSelector.favoriteDomain. System drafts must not load or modify
// campaign template records; the native built-in themes remain available.
export class SystemThemeSelectorIframe extends ThemeSelectorIframe {
    async fetchTemplateThemes() {
        return [];
    }
}

export class SystemEmailHtmlField extends MassMailingHtmlField {
    static components = {
        ...MassMailingHtmlField.components,
        ThemeSelectorIframe: SystemThemeSelectorIframe,
    };

    getThemeSelectorConfig() {
        return {
            ...super.getThemeSelectorConfig(),
            // Suppress the native "Save as Template" marketing-library tip.
            // This config is for the gallery only, not a mailing.mailing record.
            isTemplate: true,
        };
    }
}

// Native 20.0 setup() already initializes the active theme and saved blank
// gallery. Keep that lifecycle, converter, mobile preview and editor intact.
registry.category("fields").add("system_email_builder_html", {
    ...massMailingHtmlField,
    component: SystemEmailHtmlField,
});
