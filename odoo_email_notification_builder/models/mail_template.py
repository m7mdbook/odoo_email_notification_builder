from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError


class MailTemplate(models.Model):
    _inherit = "mail.template"

    builder_draft_ids = fields.One2many(
        "email.template.builder.draft", "template_id", readonly=True, groups="base.group_system",
    )
    builder_draft_count = fields.Integer(
        string="Design Drafts", compute="_compute_builder_draft_count", groups="base.group_system",
    )
    can_manage_design_drafts = fields.Boolean(
        compute="_compute_builder_draft_count", groups="base.group_system",
    )

    @api.depends("builder_draft_ids")
    @api.depends_context("uid")
    def _compute_builder_draft_count(self):
        from .native_builder import has_editor_access
        allowed = has_editor_access(self.env)
        for template in self:
            template.can_manage_design_drafts = allowed
            template.builder_draft_count = (
                self.env["email.template.builder.draft"].search_count([
                    ("template_id", "=", template.id), ("owner_id", "=", self.env.uid),
                ]) if allowed and template.id else 0
            )

    def action_open_native_builder_poc(self):
        """Open an isolated draft; never write to this template."""
        self.ensure_one()
        if not (
            self.env.user.has_group("base.group_system")
            and self.env.user.has_group("mass_mailing.group_mass_mailing_user")
        ):
            raise AccessError(_("Settings and Email Marketing access are required."))
        self.check_access("read")
        if not self.model_id:
            raise UserError(_("Choose a target model before opening the builder."))
        view = self.env.ref("odoo_email_notification_builder.native_builder_poc_form")
        return {
            "type": "ir.actions.act_window",
            "name": _("Native Email Builder (PoC)"),
            "res_model": "email.template.native.builder.poc",
            "view_mode": "form",
            "views": [(view.id, "form")],
            "target": "current",
            "context": dict(self.env.context, default_template_id=self.id),
        }

    def action_open_native_builder(self):
        self.ensure_one()
        from .native_builder import require_editor
        require_editor(self.env)
        self.check_access("write")
        return {
            "type": "ir.actions.act_window",
            "name": _("Design Drafts"),
            "res_model": "email.template.builder.draft",
            "view_mode": "list,form",
            "views": [
                (self.env.ref("odoo_email_notification_builder.builder_draft_list").id, "list"),
                (self.env.ref("odoo_email_notification_builder.builder_draft_form").id, "form"),
            ],
            "domain": [("template_id", "=", self.id), ("owner_id", "=", self.env.uid)],
            "context": {"default_template_id": self.id},
            "target": "current",
        }

    def action_native_builder_existing(self):
        self.ensure_one()
        return self.env["email.template.builder.draft"]._create_for_template(self, "existing")._form_action()

    def action_native_builder_new(self):
        self.ensure_one()
        return self.env["email.template.builder.draft"]._create_for_template(self, "new")._form_action()
