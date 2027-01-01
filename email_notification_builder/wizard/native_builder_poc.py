from odoo import _, api, fields, models
from odoo.exceptions import UserError


class NativeBuilderPoc(models.TransientModel):
    _name = "email.template.native.builder.poc"
    _description = "Isolated Native Email Template Builder PoC"

    template_id = fields.Many2one(
        "mail.template", required=True, readonly=True, ondelete="cascade"
    )

    # Exact record field names read by the native 19.0 mass_mailing widget.
    mailing_model_id = fields.Many2one(
        related="template_id.model_id", readonly=True, compute_sudo=False
    )
    mailing_model_real = fields.Char(
        related="template_id.model", readonly=True, compute_sudo=False
    )
    # Independent draft values; deliberately not related to mail.template.body_html.
    body_arch = fields.Html(
        string="Design",
        sanitize="email_outgoing",
        sanitize_output_method="html",
        translate=False,
    )
    body_html = fields.Html(
        string="Generated Email HTML",
        sanitize="email_outgoing",
    )
    generated_source = fields.Text(
        string="Generated HTML Source", compute="_compute_generated_source"
    )

    @api.depends("body_html")
    def _compute_generated_source(self):
        for draft in self:
            draft.generated_source = str(draft.body_html or "")

    def action_check_generated_html(self):
        """Check that both widget outputs exist; this is not QWeb validation."""
        self.ensure_one()
        self.check_access("read")
        if not self.body_arch or not self.body_html:
            raise UserError(_("Finish editing and wait for HTML generation before checking."))
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Draft generated"),
                "message": _(
                    "Both draft fields contain HTML. Inspect Generated HTML before continuing. "
                    "No system template has been updated."
                ),
                "type": "success",
                "sticky": False,
            },
        }
