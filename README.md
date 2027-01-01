# Email Notification Builder for Odoo 20

An open-source add-on by m7mdbook that brings Odoo's native visual Email Marketing designer to system email templates without replacing the transactional email sending engine.

**Branch:** `20.0` · **Version:** `20.0.1.0.1` · **Status:** release candidate; Odoo 20 runtime acceptance is required before production or store publication.

For Odoo 19, use the independent [19.0 branch](https://github.com/m7mdbook/odoo_email_notification_builder/tree/19.0). The technical module identifier remains `email_notification_builder`.

## Features

- Native visual blocks, themes, text, images, layout and desktop/mobile preview.
- **Design Drafts** smart button on the standard email template. Edit existing content or start a new design in an independent saved draft.
- Record-aware dynamic fields, generated HTML and native preview without sending mail.
- Preview-gated Apply, stale-source protection, version history and restoration.
- Delete unpublished or discarded drafts; applied designs and history remain protected.
- Full-width workspace; no core modifications, global editor patches, or replacement mail engine.

## Workflow

Enable developer mode and navigate to **Settings → Technical → Email Templates**. Choose or duplicate a simple template, use **Design Drafts → Edit Design / New Design**, design and save, select the preview record and use **Preview Draft**. Confirm **Apply to Template** only after reviewing the preview.

The user needs Settings, Email Marketing User and Mail Template Editor privileges. Drafts are owner-scoped. Use the native template preview after application. A generated preview is not an email send.

## Installation

1. Use an isolated Odoo **20.0** test database with custom add-on support; add the repository root to the Odoo addons path.
2. Restart Odoo and update the Apps List. Remove the Apps filter if necessary.
3. Install **Email Notification Builder** (`email_notification_builder`). Dependencies: `mail`, `mass_mailing`.
4. Validate the native editor and workflow before production use.

An existing database must be migrated to Odoo 20 by a supported database upgrade process first; do not point an Odoo 20 server at a live Odoo 19 database. The unchanged module name preserves the model/XML identity, but the upgrade of populated databases is **not certified here**. Fresh install in an isolated test database is the recommended first acceptance step. Do not install alongside the earlier development module identities `odoo_email_templates` or `odoo_email_notification_builder`.

## Testing

```bash
python -m pip install lxml
python tools/test_builder_utils.py
python tools/validate_release.py
node --test tools/test_editor_adapter.cjs
```

For actual Odoo 20 server/HOOT tests using a disposable PostgreSQL database and browser:
```bash
docker build -t notification-builder-odoo20-test -f tools/odoo20-ci.Dockerfile .
bash tools/test_odoo20.sh notification-builder-odoo20-test
```

Or run the installed Odoo 20 server with `--test-enable --test-tags /email_notification_builder --stop-after-init` on a fresh isolated database. HTTP must remain enabled for browser tests. See [Odoo 20 migration and acceptance](docs/ODOO20-ACCEPTANCE.md) for Windows instructions and the release gates.

## Scope and limitations

- Only base-language (English US) bodies can be applied or restored. Stored explicit other-language translations are protected; missing translations may fall back to the base. No multilingual editor.
- Simple public scalar field paths and safe literal fallbacks only; complex QWeb source can be inspected, but applying it or complex generated expressions is blocked.
- Remove marketing-only links, campaign tracking and visibility rules before preview/apply. The gallery excludes marketing template records; built-in native themes remain available.
- Native visual editor, converter and mail rendering are Odoo APIs. Actual client delivery, image URLs, mobile/desktop client compatibility and Enterprise/Community environments require validation.
- AI layout generation, portable import/export and other planned enhancements are not part of this compatibility release.

## Odoo Apps Store

English description, original icon, cover and supporting images: [static/description](email_notification_builder/static/description/). The cover and screenshots explicitly identify the Odoo 19 demonstration workflow until fresh Odoo 20 screenshots are captured. See [store submission](docs/ODOO-APPS-SUBMISSION.md).

**Developer:** m7mdbook · [Website](https://www.m7mdbook.com) · [LinkedIn](https://www.linkedin.com/in/m7mdbook/) · [Email](mailto:m7mdbook@gmail.com) · LGPL-3.

Historical Odoo 19 evidence: [M01](docs/M01-acceptance.md), [M02](docs/M02-acceptance.md). It does not establish Odoo 20 acceptance.
