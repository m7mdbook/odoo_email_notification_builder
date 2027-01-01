# Odoo 20.0 compatibility and release acceptance

**Target version:** 20.0.1.0.1. **Source baseline:** 19.0 commit `1faf8fa71405a04726e642b2e5f470fbd6ce7052`.
**Status:** candidate; no live Odoo 20 database or Docker daemon is available in the authoring workspace. Do not publish as verified production-ready.

## Verified upstream API changes (source inspection)

- Native `MassMailingHtmlField` imports and uses `ThemeSelectorIframe` in 20.0. Its base setup initializes the active theme and the saved blank gallery itself.
- The selected widget now subclasses that iframe and returns an empty marketing-template list without calling `mailing.mailing.action_fetch_templates`. The native common and simple themes, HTML converter, mobile preview and configuration remain intact. Suppress the gallery's marketing Save as Template tip only in our widget.
- `models.Model.check_field_access(field, "read")` replaces the old field-rights call. Preserve the real ORM field identity and record access check for every path segment. No sudo or weakened validation.
- `record._get_stored_translations("body_html")` returns a `StoredTranslations` dictionary with fallback behavior. Convert it to a plain dict before equality, digest and JSON persistence.
- Checked that native `mail.email_template_form` still has the `oe_title` insertion anchor and `can_write`, and that `_render_template(... engine="qweb", options={"post_process": True, "preserve_comments": True})` still exists. The actual view inheritance and renderer require installation tests.

Upstream refs:
- https://github.com/odoo/odoo/blob/20.0/addons/mass_mailing/static/src/fields/html_field/mass_mailing_html_field.js
- https://github.com/odoo/odoo/blob/20.0/addons/mass_mailing/static/src/themes/theme_selector/theme_selector_iframe.js
- https://github.com/odoo/odoo/blob/20.0/odoo/orm/models.py
- https://github.com/odoo/odoo/blob/20.0/addons/mail/models/mail_render_mixin.py
- https://github.com/odoo/odoo/blob/20.0/addons/mail/views/mail_template_views.xml

## Installation hotfix (20.0.1.0.1)

The Windows Odoo 20 build 20270101 reached module installation and raised
`KeyError: 'ir.model.access'`. Odoo 20 merges access permissions and record
restrictions in `ir.access`. The legacy ACL CSV and `ir.rule` XML are replaced
by the native six-row `security/ir.access.csv`. The four group permissions
retain their original CRUD sets; the two owner domains remain global
restrictions (no group, AND-ed with permissions). History and preview remain
read/create only. No core change, sudo workaround, or permission expansion.
Added static assertions plus two Odoo regression tests; live installation
and tests must be repeated on the Windows test database.

Upstream references:
- https://github.com/odoo/odoo/blob/20.0/odoo/addons/base/models/ir_access.py
- https://github.com/odoo/odoo/blob/20.0/odoo/addons/base/security/ir.access.csv
- https://github.com/odoo/odoo/blob/20.0/addons/mass_mailing/security/ir.access.csv

## Automated tests

| Suite | Purpose | Status |
| --- | --- | --- |
| Standalone Python (15 tests) | Existing helper guards plus Odoo 20 field access mock | PASS locally |
| Standalone Node (4 tests) | Registry isolation, no marketing fetch, native base setup, config | PASS locally (test doubles, not actual OWL) |
| Release structural checks | Python, XML, CSV, manifest, source refs, assets and version metadata | PASS locally; automated workflow pending |
| Odoo server TransactionCase (26 methods) | All prior tests plus exact snapshot/translation preservation, queue isolation, stale apply, history immutability, native access data and owner isolation | Not run on Odoo 20 here |
| Odoo HOOT (3 cases) | Native gallery, selected built-in theme and saved inline HTML, native widget untouched, applied readonly | Not run on Odoo 20 here |
| Actual mail delivery | SMTP test mailbox and client validation | Pending |

## Windows PowerShell — fresh isolated test DB

Use the actual Odoo 20 installation folder (example path only), ensure the
20.0 repository is in its addons_path and PostgreSQL is running. Do not switch
the local 19.0 checkout in a live server's addons path to 20.0. Clone the 20.0
branch into a separate addons directory and select an isolated Odoo 20 config.

```powershell
$root = "C:\Program Files\Odoo 20.0.YYYYMMDD"
$testDb = "builder20_acceptance_" + (Get-Date -Format "yyyyMMdd_HHmmss")
& "$root\python\python.exe" "$root\server\odoo-bin" `
  -c "$root\server\odoo.conf" -d $testDb `
  -i email_notification_builder --without-demo=all `
  --test-enable --test-tags /email_notification_builder --stop-after-init
if ($LASTEXITCODE -ne 0) { throw "Odoo acceptance failed: inspect the test log." }
```

Keep HTTP enabled; use a distinct test port if another Odoo process is running. Chrome
or Chromium must be available for HOOT browser tests. Review log counts and
the browser tests: a skipped or missing browser suite is not a pass.

The Docker workflow uses an isolated network without published ports and its own
temporary database. It does not touch the installed Odoo 19 database.

## Manual gates (all pending on Odoo 20)

1. Fresh install and update Apps List. Verify technical name, display name, icon, no registry/JS/XML errors.
2. Smart button count/empty list, owner-scoped access and new/edit design actions.
3. Reopen an empty saved draft: native theme gallery loads; no marketing templates or marketing library tip. Verify normal Email Marketing remains unchanged.
4. Select Plain Text and Start From Scratch separately; test blocks, images, dynamic fields, desktop/mobile/fullscreen, QWeb output and save/reopen.
5. Choose a preview record (Contact, then Sales Order), render values and ensure mail queue is unchanged.
6. Apply a supported simple source and confirm normal template Preview works; compare subject, sender, recipient/settings, explicit translations.
7. Restore exact previous body; verify applied/history protected even for mixed selection, discard or delete unpublished designs.
8. Attempt invalid fields, restricted field/record access, complex QWeb, marketing-only links, stale source, foreign-owner changes and preview-invalidating edits.
9. Verify actual outgoing notification using an approved test mailbox through normal Odoo workflow. Check Gmail/Outlook/mobile rendering and images/links. Do not send real customer data.
10. For an intended upgrade of a populated Odoo 19 database, use a separately restored and supported Odoo 20 migration database; verify existing drafts, snapshots and version history. Never test on the production database.
11. Capture new Odoo 20 screenshots and replace the clearly labeled Odoo 19 evidence in the store page and cover. Review scan and publish only after acceptance.

Previous Odoo 19 acceptance evidence is preserved in M01/M02 documents but is not Odoo 20 acceptance evidence.
