from odoo.exceptions import AccessError, UserError
from odoo.tests import TransactionCase, tagged
from odoo.tests.common import new_test_user


@tagged("post_install", "-at_install")
class TestNativeBuilderPoc(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.template = cls.env["mail.template"].create({
            "name": "PoC source fixture",
            "model_id": cls.env["ir.model"]._get_id("res.partner"),
            "subject": "Hello {{ object.name }}",
            "body_html": '<p>Hello <t t-out="object.name"/></p>',
        })

    def test_action_references_source_without_writing(self):
        original = self.template.body_html
        action = self.template.action_open_native_builder_poc()
        self.assertEqual(action["res_model"], "email.template.native.builder.poc")
        self.assertEqual(action["context"]["default_template_id"], self.template.id)
        self.assertEqual(self.template.body_html, original)

    def test_draft_model_and_html_isolation(self):
        original = self.template.body_html
        draft = self.env["email.template.native.builder.poc"].create({
            "template_id": self.template.id,
            "body_arch": "<div><p>Draft only</p></div>",
            "body_html": "<p>Generated draft only</p>",
        })
        self.assertEqual(draft.mailing_model_id, self.template.model_id)
        self.assertEqual(draft.mailing_model_real, "res.partner")
        self.assertIn("Generated draft only", draft.generated_source)
        result = draft.action_check_generated_html()
        self.assertEqual(result["tag"], "display_notification")
        self.template.invalidate_recordset(["body_html"])
        self.assertEqual(self.template.body_html, original)
        draft.unlink()
        self.assertTrue(self.template.exists())

    def test_missing_generated_html_is_rejected(self):
        draft = self.env["email.template.native.builder.poc"].create({
            "template_id": self.template.id,
            "body_arch": "<p>Draft</p>",
        })
        with self.assertRaises(UserError):
            draft.action_check_generated_html()

    def test_non_admin_cannot_open_or_create_draft(self):
        user = new_test_user(self.env, login="native_builder_poc_user", groups="base.group_user")
        with self.assertRaises(AccessError):
            self.template.with_user(user).action_open_native_builder_poc()
        with self.assertRaises(AccessError):
            self.env["email.template.native.builder.poc"].with_user(user).create({
                "template_id": self.template.id,
            })
