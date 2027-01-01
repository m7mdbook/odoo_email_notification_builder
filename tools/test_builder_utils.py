"""Run outside Odoo: python tools/test_builder_utils.py."""
import ast
import importlib.util
from pathlib import Path
import unittest
from xml.etree import ElementTree as ET
from types import SimpleNamespace

path = Path(__file__).resolve().parents[1] / "email_notification_builder/models/builder_utils.py"
spec = importlib.util.spec_from_file_location("builder_utils", path)
bu = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bu)


class TestBuilderUtils(unittest.TestCase):
    source = '<p>Hi <t t-out="object.partner_id.display_name or \'Customer\'"/></p>'

    def test_import_keeps_fields(self):
        arch = bu.editable_body(self.source)
        self.assertIn("o_layout", arch)
        self.assertEqual(bu.directives(arch), bu.directives(self.source))
        self.assertEqual(bu.editable_body(arch), arch)

    def test_blank(self):
        self.assertFalse(bu.editable_body(""))
        self.assertEqual(bu.directives(""), ({}, False))

    def test_simple_valid(self):
        bu.validate_candidate(self.source, bu.editable_body(self.source), self.source, publish=True)

    def test_missing_original(self):
        with self.assertRaisesRegex(ValueError, "missing"):
            bu.validate_candidate(self.source, "<p>x</p>", "<p>x</p>", publish=True)

    def test_arch_candidate_mismatch(self):
        with self.assertRaisesRegex(ValueError, "differ"):
            bu.validate_candidate("", self.source, "<p>x</p>")

    def test_complex_source(self):
        with self.assertRaisesRegex(ValueError, "source contains complex"):
            bu.validate_candidate('<t t-if="object.name">Yes</t>', self.source, self.source, publish=True)

    def test_complex_candidate(self):
        for value in ('<t t-out="object.sudo().name"/>', '<t t-out="object._private"/>',
                      '<t t-call="mail.layout"/>', '<a t-att-href="object.url">Click</a>'):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "Complex"):
                bu.validate_candidate("", value, value)

    def test_marketing_links_and_visibility(self):
        for value in ('<a href="/unsubscribe_from_list">X</a>', '<a href="https://example.org/mailing/12/view">X</a>',
                      '<div data-filter-domain="[]">X</div>', '<!--[if mso]><a href="/mail/track/1">x</a><![endif]-->'):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "marketing"):
                bu.validate_candidate("", value, value)

    def test_ordinary_links(self):
        value = '<a href="https://example.org/portal/orders/123">View</a>'
        bu.validate_candidate("", value, value, publish=True)

    def test_required_ir_model_relation_uses_cascade(self):
        """Odoo 20 prohibits restrict for Many2one relations to ir.model."""
        source = path.with_name("native_builder.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        draft = next(node for node in tree.body if isinstance(node, ast.ClassDef)
                     and node.name == "NativeBuilderDraft")
        field = next(node.value for node in draft.body if isinstance(node, ast.Assign)
                     and any(isinstance(target, ast.Name) and target.id == "mailing_model_id"
                             for target in node.targets))
        self.assertEqual(ast.literal_eval(field.args[0]), "ir.model")
        options = {kw.arg: ast.literal_eval(kw.value) for kw in field.keywords}
        self.assertTrue(options["required"])
        self.assertEqual(options["ondelete"], "cascade")

    def test_field_path_and_literal_fallback(self):
        self.assertEqual(bu.expression_field_path("object.partner_id.display_name or 'Customer'"),
                         ("partner_id", "display_name"))
        for exp in ("object.sudo().name", "object._private", "object.name or object.id",
                    "object.name and 'x'", "user.name", "object"):
            self.assertIsNone(bu.expression_field_path(exp))

    def test_record_path_checks(self):
        class Record:
            def __init__(self, model, fields, values=None):
                self._name = model
                self._fields = {k: SimpleNamespace(name=k, type=v) for k, v in fields.items()}
                self.values = values or {}
                self.env = object()
                self.access = []

            def check_access(self, operation):
                self.access.append(operation)

            def check_field_access(self, field, operation):
                self.assert_access_operation(operation)
                self.access.append(field.name)

            @staticmethod
            def assert_access_operation(operation):
                assert operation == "read"

            def __getitem__(self, name):
                return self.values[name]

            def with_env(self, env):
                return self

        partner = Record("res.partner", {"display_name": "char"})
        sale = Record("sale.order", {"partner_id": "many2one", "name": "char",
                                    "order_line": "one2many"}, {"partner_id": partner})
        bu.validate_record_fields('<t t-out="object.partner_id.display_name"/>', sale)
        self.assertIn("partner_id", sale.access)
        self.assertIn("display_name", partner.access)
        for exp in ("object.env.user.name", "object.name.invalid", "object.order_line.name",
                    "object.partner_id", "object.not_a_field"):
            with self.subTest(exp=exp), self.assertRaises(ValueError):
                bu.validate_record_fields(f'<t t-out="{exp}"/>', sale)

    def test_fullwidth_layout_scoped_to_draft(self):
        module = path.parents[1]
        views = ET.parse(module / "views/native_builder_views.xml")
        draft = views.find(".//record[@id='builder_draft_form']/field[@name='arch']/form")
        preview = views.find(".//record[@id='builder_preview_form']/field[@name='arch']/form")
        scope = "o_system_email_builder_fullwidth"
        self.assertIn(scope, draft.get("class", "").split())
        self.assertIn("o_mass_mailing_mailing_form", draft.get("class", "").split())
        self.assertNotIn(scope, preview.get("class", "").split())
        self.assertIsNone(draft.find(".//chatter"))
        asset = "email_notification_builder/static/src/css/native_builder.css"
        manifest = ast.literal_eval((module / "__manifest__.py").read_text(encoding="utf-8"))
        self.assertIn(asset, manifest["assets"]["web.assets_backend"])
        css = (module.parent / asset).read_text(encoding="utf-8")
        self.assertIn(f".o_form_view.{scope} .o_form_renderer", css)
        self.assertIn(f".o_form_view.{scope} .o_form_sheet_bg", css)
        self.assertIn("max-width: none;", css)

    def test_final_module_identity(self):
        module = path.parents[1]
        self.assertEqual(module.name, "email_notification_builder")
        manifest = ast.literal_eval((module / "__manifest__.py").read_text(encoding="utf-8"))
        for bundle in manifest.get("assets", {}).values():
            for asset in bundle:
                self.assertTrue(asset.startswith(module.name + "/"))
                self.assertTrue((module.parent / asset).is_file())
        ids = set()
        for data_file in manifest["data"]:
            if data_file.endswith(".xml"):
                ids.update(record.get("id") for record in ET.parse(module / data_file).iter("record"))
        for model in (module / "models").glob("*.py"):
            for call in ast.walk(ast.parse(model.read_text(encoding="utf-8"))):
                if (isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute)
                        and call.func.attr == "ref" and call.args
                        and isinstance(call.args[0], ast.Constant)
                        and isinstance(call.args[0].value, str)):
                    prefix, sep, xmlid = call.args[0].value.partition(".")
                    if sep and (prefix == module.name or prefix.startswith("odoo_email_") or xmlid in ids):
                        self.assertEqual(prefix, module.name)
                        self.assertIn(xmlid, ids)

    def test_digest(self):
        self.assertEqual(bu.digest({"b": 2, "a": 1}), bu.digest({"a": 1, "b": 2}))
        self.assertNotEqual(bu.digest("a", 1), bu.digest("a", 2))


if __name__ == "__main__":
    unittest.main(verbosity=2)
