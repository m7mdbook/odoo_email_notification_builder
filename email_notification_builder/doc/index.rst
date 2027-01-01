Email Notification Builder
==========================

Version 20.0.1.0.0 — Odoo 20 release candidate
-------------------------------------------

This add-on exposes Odoo's built-in visual email designer for system email
templates. It requires the Mail and Email Marketing modules. No core
modification or custom mail sending engine is required.

Getting started
---------------

1. Install the add-on on an isolated Odoo 20 environment supporting custom modules.
2. Enable developer mode and open Settings > Technical > Email Templates.
3. Choose a disposable template and click Design Drafts.
4. Edit the existing design or start a new design, save it, and select a preview record.
5. Preview the draft. No email is sent by this action.
6. Apply the validated draft only after explicit review.
7. Use Version History to restore the previous body when the current version matches.

Permissions and limits
----------------------

Settings, Email Marketing User and Mail Template Editor access are required.
Designs are owner-scoped. The base-language English US body is the write target.
Other explicit translations and non-body template fields are protected.
Only supported simple QWeb field paths can be published. Remove known
marketing-only unsubscribe, tracking and visibility rules before preview.
Actual email delivery and Odoo 20 runtime/browser acceptance are required
before production use. The current store images show an Odoo 19 demonstration.

Support
-------

Author: m7mdbook

Email: m7mdbook@gmail.com

Website: https://www.m7mdbook.com
