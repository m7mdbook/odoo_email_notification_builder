"""Conservative conversion and publication checks (no ORM dependency)."""
import ast
import hashlib
import json
import re
from collections import Counter

from lxml import html


def fragment(value):
    return html.fragment_fromstring(str(value or ""), create_parent="div")


def editable_body(source):
    # Keep the actual QWeb source, never the rendered sample values.
    if not source:
        return False
    if fragment(source).xpath(".//*[contains(concat(' ', normalize-space(@class), ' '), ' o_layout ')]"):
        return str(source)
    return (
        '<div data-name="Mailing" class="o_layout oe_unremovable oe_unmovable o_default_theme" '
        'style="background-color:#F7F7F7;">'
        '<div class="container o_mail_wrapper o_mail_regular oe_unremovable">'
        '<div class="row mw-100 mx-0"><div class="col o_mail_no_options o_mail_wrapper_td oe_structure">'
        '<section class="s_text_block o_mail_snippet_general pt24 pb24" data-snippet="s_text_block" '
        'data-name="Text" data-vxml="001"><div class="container s_allow_columns">'
        + str(source)
        + '</div></section></div></div></div></div>'
    )


def expression_field_path(expression):
    """Return a public field path rooted in object, with optional literal fallback."""
    try:
        node = ast.parse(expression.strip(), mode="eval").body
    except (SyntaxError, ValueError):
        return None

    if isinstance(node, ast.BoolOp):
        if not (
            isinstance(node.op, ast.Or) and len(node.values) == 2
            and isinstance(node.values[1], ast.Constant)
            and isinstance(node.values[1].value, (str, int, float, bool, type(None)))
        ):
            return None
        node = node.values[0]

    path = []
    while isinstance(node, ast.Attribute):
        if node.attr.startswith("_"):
            return None
        path.append(node.attr)
        node = node.value
    if not path or not isinstance(node, ast.Name) or node.id != "object":
        return None
    return tuple(reversed(path))


def simple_expression(expression):
    return expression_field_path(expression) is not None

def directives(value):
    result = Counter()
    complex_qweb = False
    for el in fragment(value).iter():
        if not isinstance(el.tag, str):
            continue
        attrs = tuple(sorted((k, v.strip()) for k, v in el.attrib.items() if k.startswith("t-")))
        if not attrs:
            continue
        result[attrs] += 1
        if len(attrs) != 1 or attrs[0][0] not in ("t-out", "t-esc") or not simple_expression(attrs[0][1]):
            complex_qweb = True
    return result, complex_qweb


# Known mass-mailing routes; this is a conservative guard, not a universal URL sanitizer.
MARKETING_LINK = re.compile(r"(?:/unsubscribe(?:_from_list)?(?:[/?#]|$)|/mailing/(?:[^\s]+)|/mail/track(?:[/?#]|$)|/mailing_view(?:[/?#]|$))", re.I)


def marketing_indicators(value):
    root = fragment(value)
    findings = set()
    for el in root.iter():
        if not isinstance(el.tag, str):
            continue
        for key, val in el.attrib.items():
            if key == "data-filter-domain":
                findings.add("Marketing visibility rule")
            if key in ("href", "src", "t-att-href", "t-attf-href", "t-att-src", "t-attf-src") and MARKETING_LINK.search(val):
                findings.add("Marketing unsubscribe, tracking or campaign link")
    # Also detect links in Outlook conditional comments.
    if MARKETING_LINK.search(str(value or "")):
        findings.add("Marketing unsubscribe, tracking or campaign link")
    return sorted(findings)


def validate_candidate(source, arch, candidate, *, publish=False):
    if not arch or not candidate:
        raise ValueError("Finish editing and wait for HTML generation.")
    if marketing_indicators(arch) or marketing_indicators(candidate):
        raise ValueError("Remove marketing-only links or visibility rules in the designer, then regenerate HTML.")
    arch_fields, arch_complex = directives(arch)
    candidate_fields, candidate_complex = directives(candidate)
    if arch_complex or candidate_complex:
        raise ValueError("Complex QWeb is not supported for publication or preview in this version.")
    if arch_fields != candidate_fields:
        raise ValueError("Dynamic fields differ between editable and generated HTML.")
    if publish:
        original_fields, original_complex = directives(source)
        if original_complex:
            raise ValueError("The source contains complex QWeb. Publication is blocked in this version.")
        if original_fields - candidate_fields:
            raise ValueError("The design is missing one or more original dynamic fields.")


# Explicit scalar terminal fields; related paths may only traverse Many2one.
SCALAR_FIELD_TYPES = frozenset({
    "char", "text", "html", "boolean", "integer", "float", "monetary",
    "date", "datetime", "selection",
})


def validate_record_fields(candidate, record):
    """Validate every placeholder against actual ORM fields and caller access.

    The standard Odoo renderer still performs rendering with the caller's
    environment. Never evaluate expressions, call field-path methods, or sudo.
    """
    fields, complex_qweb = directives(candidate)
    if complex_qweb:
        raise ValueError("Complex QWeb is not supported for publication or preview in this version.")
    for attrs in fields:
        expression = attrs[0][1]
        path = expression_field_path(expression)
        if not path:
            raise ValueError("Invalid dynamic field expression.")
        current = record
        for index, name in enumerate(path):
            field = current._fields.get(name)
            if field is None:
                raise ValueError(f"Unknown dynamic field: {current._name}.{name}")
            current.check_access("read")
            current.check_field_access(field, "read")
            if index == len(path) - 1:
                if field.type not in SCALAR_FIELD_TYPES:
                    raise ValueError(f"Unsupported dynamic field type: {current._name}.{name}")
            else:
                if field.type != "many2one":
                    raise ValueError(f"Dynamic fields may only traverse Many2one relations: {current._name}.{name}")
                current = current[name].with_env(record.env)


def digest(*values):
    return hashlib.sha256(json.dumps(values, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
