# odoo_email_notification_builder

## M02 — Native Editor Integration (Odoo 19.0)

An open-source add-on by m7mdbook that reuses Odoo's native Email Marketing designer for system email templates without replacing Odoo's transactional email engine.

**Branch:** `main` · **Version:** `19.0.0.2.9` · Development candidate.

### Odoo Apps listing

The planned store name is **Email Notification Builder**. The English description, original icon, cover and actual demonstration screenshots are in [static/description](email_notification_builder/static/description/). See [Odoo Apps submission](docs/ODOO-APPS-SUBMISSION.md) for the publishing checklist and current status.

Developer: m7mdbook · [Website](https://www.m7mdbook.com) · [LinkedIn](https://www.linkedin.com/in/m7mdbook/) · [Email](mailto:m7mdbook@gmail.com).

### Workflow

Settings → Technical → Email Templates → choose a template:

- Click the **Design Drafts** smart button (current user's draft/history count) to open a template-scoped list, including when empty.
- In that list, **Edit Design** imports its original base-language HTML into a persistent isolated draft; **New Design** opens the native theme gallery in a separate saved draft.
- Select unpublished or discarded drafts and use the standard **Actions → Delete**, or use **Delete Draft** in a draft form. Applied records and any design with version history are protected; a mixed selection containing a protected record is rejected in full.
- The draft editor fills the available form width without reserving room for a chatter; the email theme's own content width remains unchanged.
- Use native blocks, Style, Design and dynamic fields. Click **Save Draft**, choose a preview record, then **Preview Draft**.
- **Apply to Template** is a separate guarded operation for supported simple QWeb only. **Discard Draft** leaves the source untouched. **Restore Previous Body** uses a version snapshot, with stale-source protection.

### Install / upgrade

The technical name was changed before public release to `email_notification_builder`. The previous `odoo_email_templates` and `odoo_email_notification_builder` development identities are not in-place upgrade paths; use a fresh test database or back up and uninstall the previous test module before installing this one. The final repository is [m7mdbook/odoo_email_notification_builder](https://github.com/m7mdbook/odoo_email_notification_builder). The earlier [odoo_email_templates](https://github.com/m7mdbook/odoo_email_templates) repository remains untouched as development history.

On a disposable Odoo 19 Community database or an Odoo.sh development branch, add this repository's root to addons_path, restart Odoo, update the Apps List, then install technical module `email_notification_builder`. The testing administrator needs Settings, Email Marketing User and Mail Template Editor privileges. Refresh browser assets after upgrading.

No standalone editor, core modifications or global widget patches. This milestone is deliberately base-language-only and blocks complex QWeb or missing original fields. Marketing-only links/visibility rules must be removed before applying. The original sending engine remains unchanged.

**Do not deploy to production before the runtime acceptance checklist passes.** See [M02 acceptance](docs/M02-acceptance.md) for test status, safety constraints and limitations; [M01 acceptance](docs/M01-acceptance.md) records the earlier PoC.

### M01 historical reference (original module name)


A staging-only proof of concept for reusing Odoo's own `mass_mailing_html` widget on a system email template. This is not a replacement editor. No JavaScript copy, global patches, or core modifications are included.

**Branch:** `m01-native-builder-poc`. Do not merge into a production branch until staged acceptance is complete.

### Design

- Extends `mail.template` and adds an administrator-only **Native Builder (PoC)** button to its existing form.
- Opens an unsent, transient design record. The original template is a read-only reference, not the write target.
- Defines the two HTML fields required by the 19.0 native editor (`body_arch` and `body_html`), and adapts the target model via `mailing_model_id` and `mailing_model_real`.
- Uses the existing `mass_mailing_html` widget directly, including native themes, blocks, and its HTML conversion. The favorite gallery is filtered to the template model. Do not change marketing favorites during testing.
- Exposes generated HTML as text for inspection, not as an applied system template.
- No apply/publish/send/reset action is implemented. The add-on does not alter source templates, campaigns, or mail queues. Native media upload and gallery operations, if used, may create/update their normal staging resources.
- Initially starts a blank draft so the native gallery can be exercised. Importing existing HTML/QWeb and translations, apply/rollback, and persistent per-language storage belong to later milestones.

### Odoo.sh installation (development only)

1. Connect this repository to a non-production Odoo.sh project, or add the module directory to an existing Odoo.sh development branch. Ensure the project runs Odoo 19.0 and has Email Marketing installed.
2. Build a development branch with a sanitized/test database; do not deploy or merge to production.
3. Sign in with Settings administrator and Email Marketing User access; enable developer mode and update the Apps List.
4. Remove the default Apps filter and install **System Email Templates – Native Builder PoC** (`odoo_email_templates`).
5. Settings → Technical → Email Templates → open a template in the test database; click **Native Builder (PoC)**.
6. Choose Start From Scratch (not Plain Text); try native blocks and dynamic fields, inspect generated HTML, and close without copying into the real template. Confirm the original template and outgoing mail queue remain unchanged.

If using a separate repository for your Odoo.sh project, deploy this add-on directory via that project's development branch or configured submodule. This repo alone does not imply Odoo.sh integration.

### Safety and acceptance

See [M01 acceptance](docs/M01-acceptance.md). Automated Odoo server tests are supplied but must be run in a real Odoo 19 database. Local static checks are not live acceptance. This PoC is not production ready.
