{
    "name": "Email Notification Builder",
    "summary": "Design system email templates with native drag-and-drop blocks, drafts, record previews and version history",
    "version": "20.0.1.0.0",
    "description": "Compose system email notifications with the native visual editor, isolated drafts, guarded previews and version history.",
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
        "web.assets_unit_tests": [
            "email_notification_builder/static/tests/system_email_html.test.js",
        ],
        "web.assets_backend": [
            "email_notification_builder/static/src/js/system_email_html.js",
            "email_notification_builder/static/src/css/native_builder.css",
        ],
    },
    "installable": True,
    "application": False,
    "auto_install": False,
}