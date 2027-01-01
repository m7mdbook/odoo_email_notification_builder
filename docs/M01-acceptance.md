# M01 — Native Editor Integration Acceptance

Target: independent local or Odoo.sh development build, Odoo 19.0, a disposable test database. The initial live environment is a local Windows installation of Odoo 19 Community. No production deployment or outbound message is part of this milestone.

## Upstream compatibility evidence

- [Native widget registration and conversion](https://github.com/odoo/odoo/blob/19.0/addons/mass_mailing/static/src/fields/html_field/mass_mailing_html_field.js): native widget `mass_mailing_html` expects an inline field, a model reference, and produces email-ready HTML.
- [Native view contract](https://github.com/odoo/odoo/blob/19.0/addons/mass_mailing/views/mailing_mailing_views.xml#L263-L269): design `body_arch`, output `body_html`, dynamic model `mailing_model_real`.
- [Theme selector](https://github.com/odoo/odoo/blob/19.0/addons/mass_mailing/static/src/themes/theme_selector/theme_selector.js): gallery loads Marketing favorites. Use an account with Email Marketing access and avoid editing/removing favorites.
- [Standard template](https://github.com/odoo/odoo/blob/19.0/addons/mail/views/mail_template_views.xml): inherited `mail.email_template_form`; stock Body, Settings, Options and Preview stay intact.

## Live acceptance gate

Collect screenshots, console/RPC errors (with secrets/customer data redacted), and generated HTML from synthetic fixture records.

| ID | Acceptance scenario | Expected | Status |
|---|---|---|---|
| M01-01 | Install alongside mail and mass_mailing | Build/install passes, native assets load | PASS — local installation and assets confirmed |
| M01-02 | Open source from Email Templates | Existing form exposes Native Builder (PoC) only to administrators | PASS (admin path); non-admin exclusion pending M01-10 |
| M01-03 | Start new draft | Native gallery renders (requires Marketing access) | PASS — native gallery visible |
| M01-04 | Select Start From Scratch | Native builder and sidebar load | PASS — Welcome Message variant; Start From Scratch not separately tested |
| M01-05 | Drag text, image, button and column blocks | Original builder functions work; no local duplicate UI | PARTIAL — text drag/drop zones shown; completed drop and other block types not separately verified |
| M01-06 | Customize and Design | Native control changes reflect in draft | PARTIAL — native Style panel shown; changed properties not verified |
| M01-07 | Insert dynamic placeholder | Selector uses source template target model, not mailing list | PASS — Sales Order → Customer → display name |
| M01-08 | Inspect generated HTML | Draft body_arch and body_html both populated after save; expected style and QWeb placeholder syntax preserved | PASS — both draft values present; inline HTML and QWeb t-out confirmed |
| M01-09 | Close draft | Source body_html, subject, language, attachments, recipients and settings remain unchanged | PARTIAL — original visible body and subject unchanged; full field-level comparison pending |
| M01-10 | Try as non-administrator | Button absent, RPC denied, transient ACL denied | Pending live |
| M01-11 | Inspect outgoing mail queue | No outgoing email or campaign created by module | Pending live |
| M01-12 | Open the existing stock editor | Body, Settings, Options and Preview continue to work | PARTIAL — stock Body visible; Settings, Options and Preview not individually exercised |

Server tests: run `odoo-bin -d <test-db> -i odoo_email_templates --test-enable --test-tags /odoo_email_templates --stop-after-init` in a dedicated Odoo 19 test instance. Do not run this on production.

## Local live evidence — 2027-01-01

**Core PoC result: PASS.** The developer supplied screenshots of the actual Odoo 19 Community instance on Windows, using the module's M01 branch and the Sales: Payment Done system email template. The original native template gallery, Welcome Message design, Blocks/Style controls, dynamic field selector, successful check notification, Generated HTML, and return to the original system template were observed.

- The field selector resolved the Sales Order customer relation to `partner_id.display_name`.
- Generated HTML visibly contains `<t t-out="object.partner_id.display_name"/>` rather than a fixed string.
- The draft confirmation reports that both draft fields contain HTML. The original template's visible content and subject look unchanged on return to the stock form.
- This evidence verifies editor integration and serialization of this placeholder, not real-record rendering or actual delivery, arbitrary QWeb round trips, complete style parity, or a full database-level integrity comparison.

**Formal acceptance status: in progress.** M01-05, M01-06, M01-09, M01-10, M01-11 and M01-12 need additional evidence. Server TransactionCase tests have not yet been reported as executed. No outbound-email test or application of draft HTML to a live system template is authorized by M01.

## Constraints and M02 carry-forward

- Native widget behavior on a transient record, lazy assets, gallery permissions, image uploads, and placeholders must be exercised on a genuine Odoo 19 build.
- Native editor contains marketing-specific plugins. Visibility, tracking/unsubscribe content, campaign-only links and media require explicit review; generated HTML is not approved for sending.
- This PoC never copies draft HTML into the source record. Import/round-trip of arbitrary QWeb, translation preservation, real model rendering, publication, versioning and compatibility with Outlook/Gmail are not implemented.
- If the adapter fails, capture the exact RPC/OWL stack and introduce a narrow adapter on the test branch; do not patch Odoo core.
