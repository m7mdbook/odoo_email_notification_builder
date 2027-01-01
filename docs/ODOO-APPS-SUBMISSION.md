# Odoo Apps — 20.0 release candidate

| Field | Value |
| --- | --- |
| App name | Email Notification Builder |
| Technical module | email_notification_builder |
| Series / revision | 20.0 / 20.0.1.0.0 |
| Branch | 20.0 (separate from 19.0) |
| Author | m7mdbook |
| Website | https://www.m7mdbook.com |
| Support | m7mdbook@gmail.com |
| LinkedIn | https://www.linkedin.com/in/m7mdbook/ |
| License | LGPL-3 (unchanged) |
| Dependencies | mail, mass_mailing |
| Price | Unset, as in 19.0; no pricing decision/change made |

## Store package

- `__manifest__.py`: series-correct version, identity, summary, description, author, support, website, category, license, dependencies, cover.
- `static/description/index.html`: English app description, feature overview, local images, installation, limitations and support.
- `icon.png`: existing original icon.
- `cover.png`: new 1200 × 630 cover for Odoo 20, labeled to disclose the Odoo 19 demonstration screenshot.
- `editor.png`, `applied_template.png`, `version_history.png`: original user-provided Odoo 19 demo evidence; clearly identified as such, not 20.0 runtime evidence.
- `doc/index.rst`: user installation/workflow/limitations documentation.
- Existing canonical license files retained.

## Gates before publication

- [x] Initial metadata and local description/assets prepared; preserve name and technical identity.
- [x] Explicitly identify the release candidate and historical screenshots.
- [ ] Complete the Odoo 20 isolated install, server tests, browser tests, and manual workflow acceptance in [ODOO20-ACCEPTANCE.md](ODOO20-ACCEPTANCE.md).
- [ ] Capture Odoo 20 screenshots showing the native editor, preview, applied template, and version history. Replace historical screenshots and re-render the cover from the verified 20.0 editor screenshot; remove the candidate warning only after acceptance.
- [ ] Verify custom-add-on target editions and actual delivery to an approved test mailbox.
- [ ] Owner reviews pricing and publication. Display name is 26 characters; review Odoo's naming recommendation/scan.
- [ ] Register the `20.0` release branch separately and review the actual scan and rendered listing. Do not replace the existing 19.0 repo registration.
- [ ] Publish only after all required acceptance gates pass.

## Registration after acceptance

In https://apps.odoo.com/apps/upload choose Register a new repository, select the new version branch:

```text
ssh://git@github.com/m7mdbook/odoo_email_notification_builder.git#20.0
```

Check the scan state and the app listing (expected path only, not a verified public listing):
https://apps.odoo.com/apps/modules/20.0/email_notification_builder

No Odoo Apps account settings, registration, access changes, pricing or publication are effected by the repository preparation.

Official guidance:
- https://apps.odoo.com/apps/vendor-guidelines
- https://apps.odoo.com/apps/faq
- https://www.odoo.com/documentation/20.0/developer/reference/backend/module.html
