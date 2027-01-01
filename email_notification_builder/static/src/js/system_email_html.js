/** @odoo-module **/
import { registry } from "@web/core/registry";
import { MassMailingHtmlField, massMailingHtmlField } from "@mass_mailing/fields/html_field/mass_mailing_html_field";
import { ThemeSelector } from "@mass_mailing/themes/theme_selector/theme_selector";

// Scope changes to our field only. No patch of the standard Marketing editor.
class SystemThemeSelector extends ThemeSelector {
    get favoriteDomain() {
        return [["id", "=", false]];
    }
}

class SystemEmailHtmlField extends MassMailingHtmlField {
    static components = {
        ...MassMailingHtmlField.components,
        ThemeSelector: SystemThemeSelector,
    };

    setup() {
        super.setup();
        // Saved blank drafts should still show the native theme selector.
        this.updateActiveTheme();
        this.updateThemeSelector();
    }
}

registry.category("fields").add("system_email_builder_html", {
    ...massMailingHtmlField,
    component: SystemEmailHtmlField,
});
