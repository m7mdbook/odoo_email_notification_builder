from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError

from .builder_utils import digest, directives, editable_body, validate_candidate, validate_record_fields


def has_editor_access(env):
    return all(env.user.has_group(group) for group in (
        "base.group_system",
        "mass_mailing.group_mass_mailing_user",
        "mail.group_mail_template_editor",
    ))


def require_editor(env):
    if not has_editor_access(env):
        raise AccessError(_("Settings, Email Marketing and Mail Template Editor access are required."))


def snapshot(template):
    # Odoo 20 exposes the record-level API and returns StoredTranslations,
    # which has implicit language fallback. Copy real stored entries to a plain
    # dict so equality, JSON persistence and restoration use exact snapshots.
    translations = template._get_stored_translations("body_html")
    return dict(translations or {})


def lock(record):
    record.lock_for_update(allow_referencing=True)
    record.invalidate_recordset()


def body_only_write(template, body, expected_other):
    template.with_context(lang="en_US").write({"body_html": body or False})
    result = snapshot(template)
    if {k: v for k, v in result.items() if k != "en_US"} != expected_other:
        raise UserError(_("Other language translations changed. The operation was rolled back."))
    return result


class NativeBuilderDraft(models.Model):
    _name = "email.template.builder.draft"
    _description = "System Email Template Design Draft"
    _order = "write_date desc, id desc"
    _rec_name = "template_id"

    template_id = fields.Many2one("mail.template", required=True, readonly=True, ondelete="cascade")
    owner_id = fields.Many2one("res.users", required=True, readonly=True, ondelete="restrict")
    mode = fields.Selection([("existing", "Edit existing design"), ("new", "Start new design")], required=True, readonly=True)
    state = fields.Selection([("draft", "Draft"), ("applied", "Applied"), ("discarded", "Discarded")], default="draft", readonly=True, required=True)
    # Odoo forbids restrict on ir.model; match mail.template.model_id.
    mailing_model_id = fields.Many2one("ir.model", readonly=True, required=True, ondelete="cascade")
    mailing_model_real = fields.Char(related="mailing_model_id.model", readonly=True)
    source_snapshot = fields.Json(readonly=True, groups="base.group_system")
    source_complex = fields.Boolean(compute="_compute_source_complex")
    body_arch = fields.Html(string="Design", sanitize="email_outgoing", sanitize_output_method="html", translate=False)
    body_html = fields.Html(string="Generated Email HTML", sanitize="email_outgoing", translate=False)
    generated_source = fields.Text(compute="_compute_generated_source")
    test_record_id = fields.Many2oneReference("Preview record", model_field="mailing_model_real")
    validated_digest = fields.Char(readonly=True, copy=False)
    version_ids = fields.One2many("email.template.builder.version", "draft_id", readonly=True)

    @api.depends("source_snapshot")
    def _compute_source_complex(self):
        for rec in self:
            rec.source_complex = directives((rec.source_snapshot or {}).get("en_US"))[1]

    @api.depends("body_html")
    def _compute_generated_source(self):
        for rec in self:
            rec.generated_source = str(rec.body_html or "")

    @api.model_create_multi
    def create(self, vals_list):
        require_editor(self.env)
        # New drafts only via the server-controlled factory. A caller cannot forge a baseline.
        raise AccessError(_("Open a draft from its system email template."))

    @api.model
    def _create_for_template(self, template, mode):
        require_editor(self.env)
        template.ensure_one()
        template.check_access("write")
        if mode not in ("existing", "new") or not template.model_id:
            raise UserError(_("Choose a valid target model and design mode."))
        lock(template)
        original = snapshot(template)
        # The list action carries default_template_id; do not trust any injected
        # default_* values for lifecycle, baseline, or generated HTML fields.
        clean_context = {key: value for key, value in self.env.context.items() if not key.startswith("default_")}
        return super(NativeBuilderDraft, self.with_context(clean_context)).create({
            "template_id": template.id,
            "owner_id": self.env.uid,
            "mode": mode,
            "state": "draft",
            "mailing_model_id": template.model_id.id,
            "source_snapshot": original,
            "body_arch": editable_body(original.get("en_US")) if mode == "existing" else False,
        })

    def _create_from_list(self, mode):
        require_editor(self.env)
        template_id = self.env.context.get("default_template_id")
        if not isinstance(template_id, int) or isinstance(template_id, bool) or template_id <= 0:
            raise UserError(_("Open Design Drafts from a system email template first."))
        template = self.env["mail.template"].browse(template_id).exists()
        if not template:
            raise UserError(_("The source email template no longer exists."))
        return self._create_for_template(template, mode)._form_action()

    def action_create_existing_design(self):
        # display="always" list buttons may be called with an empty recordset.
        return self._create_from_list("existing")

    def action_create_new_design(self):
        return self._create_from_list("new")

    def _check_owner(self):
        require_editor(self.env)
        self.check_access("write")
        if any(rec.owner_id != self.env.user for rec in self):
            raise AccessError(_("You can edit only your own drafts."))

    def _check_open(self):
        self._check_owner()
        if any(rec.state != "draft" for rec in self):
            raise UserError(_("Only draft designs can be changed."))

    def write(self, vals):
        if not set(vals) <= {"body_arch", "body_html", "test_record_id"}:
            raise AccessError(_("Draft lifecycle fields cannot be changed directly."))
        self._check_owner()
        for rec in self.sorted("id"):
            lock(rec)
        self._check_open()
        vals = dict(vals, validated_digest=False)
        # Do not retain an obsolete generated value when only the architecture changes.
        if "body_arch" in vals and "body_html" not in vals:
            vals["body_html"] = False
        return super().write(vals)

    def unlink(self):
        if not self:
            return super().unlink()
        require_editor(self.env)
        self.check_access("unlink")
        # Serialize deletion with apply/restore and re-read state under lock.
        # Do not trust a UI flag, context or a prior selection check.
        for rec in self.sorted("id"):
            lock(rec)
        self.check_access("unlink")
        if any(rec.owner_id != self.env.user for rec in self):
            raise AccessError(_("You can delete only your own drafts."))
        if any(rec.state not in ("draft", "discarded") or rec.version_ids for rec in self):
            raise UserError(_("Applied designs and designs with version history cannot be deleted. Deselect them and try again."))
        return super().unlink()

    def action_delete_draft(self):
        self.ensure_one()
        self.check_access("unlink")
        template = self.template_id
        self.unlink()
        return template.action_open_native_builder()

    def copy(self, default=None):
        raise AccessError(_("Create a new draft from the system email template."))

    def _assert_source_current(self):
        self.ensure_one()
        template = self.template_id
        template.check_access("write")
        lock(template)
        if template.model_id != self.mailing_model_id or snapshot(template) != (self.source_snapshot or {}):
            raise UserError(_("The source template body or model changed. Start a new draft."))
        return template

    def _candidate(self, publish=False):
        try:
            validate_candidate(
                (self.source_snapshot or {}).get("en_US"),
                self.body_arch, self.body_html, publish=publish,
            )
        except ValueError as exc:
            raise UserError(str(exc)) from exc
        return str(self.body_html)

    def _render(self, template, candidate):
        if not self.test_record_id:
            raise UserError(_("Select a record for the preview."))
        record = self.env[self.mailing_model_real].browse(self.test_record_id).exists()
        if not record:
            raise UserError(_("The preview record does not exist."))
        record.check_access("read")
        # _has_unsafe_expression_template_qweb classifies expressions for
        # Odoo's restricted/regex rendering path; True is not an unconditional
        # denial for a Mail Template Editor. Keep the M02 allowlist, check
        # actual ORM fields and ACLs, then use Odoo's native rendering policy.
        require_editor(self.env)
        try:
            validate_record_fields(candidate, record)
        except ValueError as exc:
            raise UserError(str(exc)) from exc
        renderer = template.with_context(lang="en_US")
        return renderer._render_template(
            candidate, self.mailing_model_real, [record.id], engine="qweb",
            options={"post_process": True, "preserve_comments": True},
        )[record.id]

    def _digest(self):
        return digest(str(self.body_arch or ""), str(self.body_html or ""), self.test_record_id, self.source_snapshot or {})

    def action_save_draft(self):
        """Confirm the native form save; never publish or touch the source."""
        self.ensure_one()
        self._check_open()
        # Odoo's FormController saves the record before calling an object button.
        # Do not claim the inline HTML is ready while conversion is incomplete.
        if self.body_arch and not self.body_html:
            title = _("Design saved")
            message = _("The editable design is stored. Generated HTML is not ready yet; wait for the editor and save again.")
            notification_type = "warning"
        else:
            title = _("Draft saved")
            message = _("The draft is stored. The original system template has not been updated.")
            notification_type = "success"
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": title,
                "message": message,
                "type": notification_type,
                "sticky": False,
            },
        }

    def action_preview(self):
        self.ensure_one()
        self._check_owner()
        lock(self)
        self._check_open()
        template = self._assert_source_current()
        rendered = self._render(template, self._candidate())
        super().write({"validated_digest": self._digest()})
        preview = self.env["email.template.builder.preview"]._create_preview(self, rendered)
        return {
            "type": "ir.actions.act_window",
            "name": _("Preview — no email sent"),
            "res_model": preview._name,
            "res_id": preview.id,
            "view_mode": "form",
            "views": [(self.env.ref("email_notification_builder.builder_preview_form").id, "form")],
            "target": "new",
        }

    def action_apply(self):
        self.ensure_one()
        self._check_owner()
        lock(self)
        self._check_open()
        template = self._assert_source_current()
        if not self.validated_digest or self.validated_digest != self._digest():
            raise UserError(_("Preview the current saved draft before applying it."))
        candidate = self._candidate(publish=True)
        self._render(template, candidate)
        before = snapshot(template)
        after = body_only_write(template, candidate, {k: v for k, v in before.items() if k != "en_US"})
        # Ensure native persistence did not remove any dynamic directives.
        if directives(candidate) != directives(after.get("en_US")):
            raise UserError(_("Saving changed the dynamic fields. The operation was rolled back."))
        self.env["email.template.builder.version"]._record_version(self, before, after, "apply")
        super().write({"state": "applied"})
        return self._template_action()

    def action_discard(self):
        self.ensure_one()
        self._check_owner()
        lock(self)
        self._check_open()
        super().write({"state": "discarded", "validated_digest": False})
        return self._template_action()

    def action_restore_previous_body(self):
        self.ensure_one()
        self._check_owner()
        version = self.version_ids.filtered(lambda v: v.kind == "apply")[:1]
        if self.state != "applied" or not version:
            raise UserError(_("There is no applied version to restore."))
        return version.action_restore()

    def _template_action(self):
        return {"type": "ir.actions.act_window", "res_model": "mail.template", "res_id": self.template_id.id,
                "view_mode": "form", "target": "current"}

    def _form_action(self):
        return {"type": "ir.actions.act_window", "name": _("Native Email Builder"),
                "res_model": self._name, "res_id": self.id, "view_mode": "form",
                "views": [(self.env.ref("email_notification_builder.builder_draft_form").id, "form")],
                "target": "current"}


class NativeBuilderVersion(models.Model):
    _name = "email.template.builder.version"
    _description = "System Email Template Body History"
    _order = "id desc"

    draft_id = fields.Many2one("email.template.builder.draft", required=True, readonly=True, ondelete="cascade")
    owner_id = fields.Many2one(related="draft_id.owner_id", store=True, readonly=True)
    kind = fields.Selection([("apply", "Apply"), ("restore", "Restore")], required=True, readonly=True)
    before_snapshot = fields.Json(readonly=True, groups="base.group_system")
    after_snapshot = fields.Json(readonly=True, groups="base.group_system")

    @api.model_create_multi
    def create(self, vals_list):
        raise AccessError(_("History is created by the builder only."))

    @api.model
    def _record_version(self, draft, before, after, kind):
        require_editor(self.env)
        return super(NativeBuilderVersion, self).create({
            "draft_id": draft.id, "kind": kind, "before_snapshot": before, "after_snapshot": after,
        })

    def action_restore(self):
        self.ensure_one()
        require_editor(self.env)
        self.check_access("read")
        draft = self.draft_id
        draft._check_owner()
        lock(draft)
        template = draft.template_id
        template.check_access("write")
        lock(template)
        current = snapshot(template)
        if template.model_id != draft.mailing_model_id or current != (self.after_snapshot or {}):
            raise UserError(_("The template no longer matches this version. Restore is blocked."))
        before = self.before_snapshot or {}
        restored = body_only_write(template, before.get("en_US"), {k: v for k, v in before.items() if k != "en_US"})
        if restored != before:
            raise UserError(_("Exact restoration failed. The operation was rolled back."))
        self._record_version(draft, current, restored, "restore")
        return draft._template_action()


class NativeBuilderPreview(models.TransientModel):
    _name = "email.template.builder.preview"
    _description = "Rendered System Email Draft Preview"

    draft_id = fields.Many2one("email.template.builder.draft", readonly=True, required=True, ondelete="cascade")
    body = fields.Html(readonly=True, sanitize=True)

    @api.model_create_multi
    def create(self, vals_list):
        raise AccessError(_("Preview is generated by the builder only."))

    @api.model
    def _create_preview(self, draft, body):
        require_editor(self.env)
        return super(NativeBuilderPreview, self).create({"draft_id": draft.id, "body": body})
