{
    "name": "Email Notification Builder",
    "summary": "Design system email templates with native drag-and-drop blocks, drafts, record previews and version history",
    "version": "19.0.0.2.8",
    "author": "m7mdbook",
    "website": "https://www.m7mdbook.com",
    "support": "m7mdbook@gmail.com",
    "images": ["static/description/cover.png"],
    "category": "Technical",
    "license": "LGPL-3",
    "depends": ["mail", "mass_mailing"],
    "data": [
        "security/ir.model.access.csv",
        "security/builder_security.xml",
        "views/native_builder_views.xml",
        "wizard/native_builder_poc_views.xml",
        "views/mail_template_views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "odoo_email_notification_builder/static/src/js/system_email_html.js",
            "odoo_email_notification_builder/static/src/css/native_builder.css",
        ],
    },
    "installable": True,
    "application": False,
    "auto_install": False,
}