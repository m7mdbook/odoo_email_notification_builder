# Odoo Apps — Email Notification Builder

## Listing metadata

| Field | Value |
| --- | --- |
| App name | Email Notification Builder |
| Technical module name | email_notification_builder |
| Odoo series | 19.0 |
| Candidate version | 19.0.0.2.9 |
| Author | m7mdbook |
| Website | https://www.m7mdbook.com |
| Support/contact | m7mdbook@gmail.com |
| Developer LinkedIn | https://www.linkedin.com/in/m7mdbook/ |
| License | LGPL-3 (unchanged) |
| Dependencies | mail, mass_mailing |
| Price | Unset (would be free on Odoo Apps); final price/release decision pending |

The technical name has been finalized before publication. The final repository is https://github.com/m7mdbook/odoo_email_notification_builder; the new module is a fresh-install identity, not a migration of either old development identity (`odoo_email_templates` or `odoo_email_notification_builder`). The full display name is 26 characters (one character above Odoo's 25-character naming recommendation); review the store scan and shorten the display name if requested.

The store page is generated from the module manifest and `static/description/index.html`. Assets are stored under `static/description/`:

- `icon.png` — 256 × 256 application icon.
- `cover.png` — 1200 × 630 original cover with the real editor screenshot.
- `editor.jpg` — native editor, full-width workspace and example payment confirmation.
- `applied_template.jpg` — original template displaying the applied design and the smart button.
- `version_history.jpg` — example Apply entry and restore action.

All screenshots are operator-provided demonstration data. The listing is in English. Its description links only to the support email and embeds local images. The website is in the standard manifest metadata; LinkedIn is documented here and in the GitHub README instead of adding an external-platform link to the store description. The canonical LGPL-3 and accompanying GPL-3 license texts are included without changing the declared license.

## Pre-submission checklist

- [x] English description, icon, cover, actual supporting screenshots.
- [x] Descriptive name, version, author, website, support, license and dependencies. The display name is one character above the recommended length; verify during review.
- [x] No JavaScript, external images, third-party promotional links or unsupported features in the listing.
- [x] Document development status, base-language scope, complex-QWeb publication restriction and preview-only behavior.
- [ ] Review the listing with the owner and decide whether the app should stay free or have an explicit price.
- [ ] Run the current Odoo acceptance suite and finish the remaining manual acceptance gates in M02-acceptance.md, including actual test mailbox delivery and other supported target environments.
- [ ] Select the release commit, publish or prepare the `19.0` branch after approval, and ensure Odoo Apps can read the repository.
- [ ] Sign in to Odoo Apps and register the repository.
- [ ] Check the generated live listing after scanning and correct any formatting or validation issues before announcing it.

## Registration (after approval)

1. Open https://apps.odoo.com/apps/upload and sign in.
2. Register the release repository using the Odoo 19.0 branch. Once that branch exists and is approved, the expected SSH registration URL is:

```
ssh://git@github.com/m7mdbook/odoo_email_notification_builder#19.0
```

3. For a private repository, grant the Odoo Apps GitHub account `online-odoo` the required repository-specific read access.
4. Review the store scan, cover, icon, description, compatibility metadata, dependencies, license and final price before releasing.

Do not register the current main development-candidate branch as a production release. The 19.0 release branch must first be approved and created. No repository access changes, store registration, price or release approval are performed by this preparation.

References:
- https://apps.odoo.com/apps/vendor-guidelines
- https://apps.odoo.com/apps/upload
- https://apps.odoo.com/apps/faq
