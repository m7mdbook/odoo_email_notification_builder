from odoo.exceptions import AccessError, UserError
from odoo.tests import TransactionCase, tagged
from odoo.tests.common import new_test_user

from ..models.native_builder import snapshot


@tagged("post_install", "-at_install")
class TestNativeBuilder(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.editor = new_test_user(
            cls.env, login="m02_editor",
            groups="base.group_system,mass_mailing.group_mass_mailing_user,mail.group_mail_template_editor",
        )
        cls.partner = cls.env["res.partner"].create({"name": "Native Builder Fixture"})
        cls.template = cls.env["mail.template"].with_context(lang="en_US").create({
            "name": "M02 fixture",
            "model_id": cls.env["ir.model"]._get_id("res.partner"),
            "subject": "Hello {{ object.name }}",
            "body_html": '<p>Hello <t t-out="object.name"/></p>',
        })
        cls.template = cls.template.with_user(cls.editor).with_context(lang="en_US")

    def _draft(self, source=None):
        source = source or self.template
        action = source.action_native_builder_existing()
        return self.env["email.template.builder.draft"].with_user(self.editor).browse(action["res_id"])

    def _fill(self, draft, markup='<p>New greeting <t t-out="object.name"/></p>'):
        draft.write({"body_arch": markup, "body_html": markup, "test_record_id": self.partner.id})

    def test_persistent_import_and_no_source_write_until_apply(self):
        before = snapshot(self.template)
        subject = self.template.subject
        draft = self._draft()
        self.assertIn("o_layout", draft.body_arch)
        self.assertIn("object.name", draft.body_arch)
        self._fill(draft)
        self.assertEqual(snapshot(self.template), before)
        preview = draft.action_preview()
        rendered = self.env[preview["res_model"]].with_user(self.editor).browse(preview["res_id"])
        self.assertIn("Native Builder Fixture", rendered.body)
        self.assertEqual(snapshot(self.template), before)
        draft.action_apply()
        self.assertIn("New greeting", self.template.body_html)
        self.assertEqual(self.template.subject, subject)
        self.assertEqual(draft.state, "applied")
        self.assertEqual(len(draft.version_ids), 1)
        draft.version_ids.action_restore()
        self.assertEqual(snapshot(self.template), before)
        self.assertEqual(len(draft.version_ids), 2)

    def test_explicit_save_notification_does_not_publish(self):
        before = snapshot(self.template)
        draft = self._draft()
        self._fill(draft)
        result = draft.action_save_draft()
        self.assertEqual(result["tag"], "display_notification")
        self.assertEqual(result["params"]["type"], "success")
        self.assertEqual(draft.state, "draft")
        self.assertEqual(snapshot(self.template), before)
        draft.write({"body_arch": "<p>Updated draft</p>"})
        self.assertEqual(draft.action_save_draft()["params"]["type"], "warning")
        self.assertEqual(snapshot(self.template), before)

    def test_related_display_name_preview_with_native_renderer(self):
        parent = self.env["res.partner"].create({"name": "M02 Parent Fixture"})
        self.partner.parent_id = parent
        draft = self._draft()
        self._fill(draft, '<p>New <t t-out="object.parent_id.display_name"/> <t t-out="object.name"/></p>')
        result = draft.action_preview()
        preview = self.env[result["res_model"]].with_user(self.editor).browse(result["res_id"])
        self.assertIn("M02 Parent Fixture", preview.body)
        draft.action_apply()
        self.assertIn("object.parent_id.display_name", self.template.body_html)

    def test_unknown_or_nonrelational_paths_rejected(self):
        draft = self._draft()
        for expression in ("object.env.user.name", "object.name.invalid", "object.unknown_field"):
            self._fill(draft, f'<p><t t-out="{expression}"/></p>')
            with self.assertRaises(UserError):
                draft.action_preview()

    def test_preview_invalidated_on_edit(self):
        draft = self._draft()
        self._fill(draft)
        draft.action_preview()
        self._fill(draft, '<p>Edit <t t-out="object.name"/></p>')
        with self.assertRaises(UserError):
            draft.action_apply()

    def test_stale_source_blocked(self):
        draft = self._draft()
        self._fill(draft)
        self.template.write({"body_html": "<p>External change</p>"})
        with self.assertRaises(UserError):
            draft.action_preview()

    def test_missing_field_blocked(self):
        draft = self._draft()
        self._fill(draft, "<p>No original placeholder</p>")
        draft.action_preview()
        with self.assertRaises(UserError):
            draft.action_apply()

    def test_marketing_link_blocked(self):
        draft = self._draft()
        self._fill(draft, '<a href="/unsubscribe_from_list">Unsubscribe</a>')
        with self.assertRaises(UserError):
            draft.action_preview()

    def test_complex_source_blocked(self):
        self.template.write({"body_html": '<p t-if="object.name">Conditional</p>'})
        draft = self._draft()
        self.assertTrue(draft.source_complex)
        self._fill(draft)
        draft.action_preview()
        with self.assertRaises(UserError):
            draft.action_apply()

    def test_discard_and_direct_mutation(self):
        before = snapshot(self.template)
        draft = self._draft()
        self._fill(draft)
        with self.assertRaises(AccessError):
            draft.write({"state": "applied"})
        with self.assertRaises(AccessError):
            draft.create({"template_id": self.template.id})
        draft.action_discard()
        self.assertEqual(draft.state, "discarded")
        self.assertEqual(snapshot(self.template), before)
        with self.assertRaises(UserError):
            self._fill(draft)

    def test_no_access_for_regular_user(self):
        user = new_test_user(self.env, login="m02_regular", groups="base.group_user")
        with self.assertRaises(AccessError):
            self.template.with_user(user).action_native_builder_new()

    def test_smart_button_count_and_list_creation(self):
        before = snapshot(self.template)
        self.assertTrue(self.template.can_manage_design_drafts)
        self.assertEqual(self.template.builder_draft_count, 0)
        action = self.template.action_open_native_builder()
        self.assertEqual(action["res_model"], "email.template.builder.draft")
        self.assertEqual(action["view_mode"], "list,form")
        self.assertEqual(action["domain"], [
            ("template_id", "=", self.template.id), ("owner_id", "=", self.editor.id),
        ])
        drafts = self.env["email.template.builder.draft"].with_user(self.editor).with_context(**action["context"])
        # List header buttons work without a selected record and preserve the factory.
        existing_action = drafts.action_create_existing_design()
        existing = drafts.browse(existing_action["res_id"])
        self.assertEqual(existing.mode, "existing")
        self.assertEqual(existing.template_id, self.template)
        self.assertIn("object.name", existing.body_arch)
        self.assertEqual(self.template.builder_draft_count, 1)
        new_action = drafts.action_create_new_design()
        new = drafts.browse(new_action["res_id"])
        self.assertEqual(new.mode, "new")
        self.assertFalse(new.body_arch)
        self.assertEqual(self.template.builder_draft_count, 2)
        self.assertEqual(snapshot(self.template), before)
        with self.assertRaises(UserError):
            drafts.with_context(default_template_id=False).action_create_new_design()

    def test_list_factory_ignores_forged_defaults(self):
        drafts = self.env["email.template.builder.draft"].with_user(self.editor).with_context(
            default_template_id=self.template.id, default_state="applied",
            default_validated_digest="forged", default_body_html="<p>Forged</p>",
            default_owner_id=self.env.uid,
        )
        draft = drafts.browse(drafts.action_create_new_design()["res_id"])
        self.assertEqual(draft.state, "draft")
        self.assertEqual(draft.owner_id, self.editor)
        self.assertFalse(draft.validated_digest)
        self.assertFalse(draft.body_html)

    def test_bulk_delete_unpublished_and_discarded_drafts(self):
        before = snapshot(self.template)
        first = self._draft()
        self._fill(first)
        preview_action = first.action_preview()
        preview = self.env[preview_action["res_model"]].with_user(self.editor).browse(preview_action["res_id"])
        second = self._draft()
        second.action_discard()
        self.assertEqual(self.template.builder_draft_count, 2)
        (first | second).unlink()
        self.assertFalse((first | second).exists())
        self.assertFalse(preview.exists())
        self.assertEqual(self.template.builder_draft_count, 0)
        self.assertEqual(snapshot(self.template), before)

    def test_delete_cannot_remove_applied_or_restored_history(self):
        original = snapshot(self.template)
        applied = self._draft()
        self._fill(applied)
        applied.action_preview()
        applied.action_apply()
        after = snapshot(self.template)
        pending = self._draft()
        with self.assertRaises(UserError):
            (pending | applied).unlink()
        self.assertTrue(pending.exists())
        self.assertTrue(applied.exists())
        self.assertEqual(len(applied.version_ids), 1)
        self.assertEqual(snapshot(self.template), after)
        applied.action_restore_previous_body()
        with self.assertRaises(UserError):
            applied.unlink()
        self.assertEqual(len(applied.version_ids), 2)
        self.assertEqual(snapshot(self.template), original)
        result = pending.action_delete_draft()
        self.assertFalse(pending.exists())
        self.assertEqual(result["res_model"], "email.template.builder.draft")
        self.assertEqual(snapshot(self.template), original)
        self.assertEqual(self.template.builder_draft_count, 1)

    def test_delete_and_count_are_owner_scoped(self):
        draft = self._draft()
        other = new_test_user(
            self.env, login="m02_other_editor",
            groups="base.group_system,mass_mailing.group_mass_mailing_user,mail.group_mail_template_editor",
        )
        other_template = self.template.with_user(other)
        self.assertTrue(other_template.can_manage_design_drafts)
        self.assertEqual(other_template.builder_draft_count, 0)
        action = other_template.action_open_native_builder()
        other_drafts = self.env["email.template.builder.draft"].with_user(other)
        self.assertFalse(other_drafts.search(action["domain"]))
        with self.assertRaises(AccessError):
            draft.with_user(other).unlink()
        self.assertTrue(draft.exists())
        self.assertEqual(self.template.builder_draft_count, 1)


    def test_20_snapshot_is_exact_plain_dict_preserving_explicit_language(self):
        self.env["res.lang"]._activate_lang("fr_FR")
        translated = '<p>Bonjour <t t-out="object.name"/></p>'
        self.template.with_context(lang="fr_FR").write({"body_html": translated})
        original = snapshot(self.template)
        self.assertIs(type(original), dict)
        self.assertIn("fr_FR", original)
        self.assertEqual(original["fr_FR"], self.template.with_context(lang="fr_FR").body_html)
        self.assertNotIn("nonexistent", original)

        draft = self._draft()
        self._fill(draft)
        draft.action_preview()
        draft.action_apply()
        applied = snapshot(self.template)
        self.assertEqual(applied["fr_FR"], original["fr_FR"])
        self.assertNotEqual(applied["en_US"], original["en_US"])

        draft.action_restore_previous_body()
        self.assertEqual(snapshot(self.template), original)

    def test_preview_and_apply_do_not_enqueue_mail(self):
        mail_model = self.env["mail.mail"].sudo()
        before = mail_model.search_count([])
        draft = self._draft()
        self._fill(draft)
        draft.action_preview()
        self.assertEqual(mail_model.search_count([]), before)
        draft.action_apply()
        self.assertEqual(mail_model.search_count([]), before)
        draft.action_restore_previous_body()
        self.assertEqual(mail_model.search_count([]), before)

    def test_stale_template_cannot_apply_after_preview(self):
        draft = self._draft()
        self._fill(draft)
        draft.action_preview()
        self.template.write({"body_html": "<p>Changed externally</p>"})
        current = snapshot(self.template)
        with self.assertRaises(UserError):
            draft.action_apply()
        self.assertEqual(snapshot(self.template), current)
        self.assertEqual(draft.state, "draft")
        self.assertFalse(draft.version_ids)

    def test_history_cannot_be_modified_by_rpc(self):
        draft = self._draft()
        self._fill(draft)
        draft.action_preview()
        draft.action_apply()
        version = draft.version_ids
        with self.assertRaises(AccessError):
            version.write({"kind": "restore"})
        with self.assertRaises(AccessError):
            version.unlink()
        with self.assertRaises(AccessError):
            version.create({"draft_id": draft.id, "kind": "restore"})
        self.assertEqual(version.kind, "apply")

    def test_20_access_records_preserve_permissions_and_global_restrictions(self):
        expected = {
            "access_email_template_native_builder_poc_system": ("email.template.native.builder.poc", "crud", True, False),
            "access_builder_draft_system": ("email.template.builder.draft", "crud", True, False),
            "access_builder_version_system": ("email.template.builder.version", "cr", True, False),
            "access_builder_preview_system": ("email.template.builder.preview", "cr", True, False),
            "builder_draft_owner_rule": ("email.template.builder.draft", "crud", False, True),
            "builder_version_owner_rule": ("email.template.builder.version", "crud", False, True),
        }
        for xmlid, (model, operation, permission, restriction) in expected.items():
            access = self.env.ref(f"email_notification_builder.{xmlid}")
            self.assertEqual(access._name, "ir.access")
            self.assertEqual(access.model_id.model, model)
            self.assertEqual(access.operation, operation)
            self.assertTrue(access.active)
            self.assertEqual(
                access.group_id,
                self.env.ref("base.group_system") if permission else self.env["res.groups"],
            )
            if restriction:
                self.assertEqual(access.domain, "[('owner_id', '=', user.id)]")
            else:
                self.assertFalse(access.domain)

    def test_20_global_owner_restrictions_protect_direct_reads_and_searches(self):
        draft = self._draft()
        self._fill(draft)
        draft.action_preview()
        draft.action_apply()
        version = draft.version_ids
        other = new_test_user(
            self.env, login="m20_other_owner",
            groups="base.group_system,mass_mailing.group_mass_mailing_user,mail.group_mail_template_editor",
        )
        regular = new_test_user(self.env, login="m20_regular_read", groups="base.group_user")
        for record in (draft, version):
            self.assertTrue(record.with_user(self.editor).search([("id", "=", record.id)]))
            self.assertFalse(record.with_user(other).search([("id", "=", record.id)]))
            with self.assertRaises(AccessError):
                record.with_user(other).read(["id", "owner_id"])
            with self.assertRaises(AccessError):
                record.with_user(regular).read(["id", "owner_id"])
