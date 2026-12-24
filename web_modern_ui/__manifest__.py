# Copyright 2026 Ibrahim Aljuhani <odoo@ia.sa>
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0).
{
    "name": "Modern Backend UI",
    "summary": "A full-screen home menu, a branded navbar and a dark mode for Odoo Community",
    "description": """
Modern Backend UI
=================

Gives the Odoo Community backend a modern look:

* a full-screen home menu with every app, a live search over apps and menus
  (hidden until you type), keyboard navigation (arrows, Tab, Enter, Esc) and
  hold-and-drag ordering saved per user;
* drop files on the home menu to send them to an app (Odoo's share window),
  and, offline, the apps not yet opened on the device are greyed out;
* the home menu has its own address (/odoo), so the browser Back button returns to it;
* a navbar button that switches between the home menu and the open app;
* a branded gradient navbar with the current app's icon, see-through on the home menu;
* a language switch in the navbar when two languages or more are active;
* a dark mode: light, dark or the same as the device, chosen in My Preferences
  (or switched from the user menu) and kept with the user on every device;
* softer forms, lists and cards, Odoo purple buttons, teal links and checkboxes, brand-coloured notebook
  tabs and a matching login page;
* one font for Arabic and Latin: IBM Plex Sans Arabic (SIL OFL 1.1), served locally;
* phones: touch hold-to-move;
* full right-to-left and Arabic support.

Written from scratch on the Community web client. It does not use or depend on
any Enterprise code, and Odoo refuses to install it next to web_enterprise.
Uninstalling it leaves the database as it was before the install.
    """,
    "version": "20.0.1.1.1",
    "category": "Tools",
    "author": "Ibrahim Aljuhani",
    "maintainer": "Ibrahim Aljuhani",
    "support": "odoo@ia.sa",
    "website": "https://odoo.ia.sa/modules/",
    "license": "LGPL-3",
    "depends": ["web"],
    # Community only: Enterprise has its own home menu and dark mode. Odoo
    # refuses to install the two together, whichever comes first.
    "excludes": ["web_enterprise"],
    "data": [
        "views/webclient_templates.xml",
        "views/res_users_views.xml",
    ],
    "assets": {
        # Brand colours and softer corners: before web's own variables, so they win.
        "web._assets_primary_variables": [
            (
                "before",
                "web/static/src/scss/primary_variables.scss",
                "web_modern_ui/static/src/scss/variables/primary_variables.scss",
            ),
        ],
        "web._assets_backend_helpers": [
            (
                "before",
                "web/static/src/scss/bootstrap_overridden.scss",
                "web_modern_ui/static/src/scss/variables/bootstrap_overridden.scss",
            ),
        ],
        "web.assets_backend": [
            "web_modern_ui/static/src/**/*.js",
            "web_modern_ui/static/src/**/*.xml",
            "web_modern_ui/static/src/scss/backend/*.scss",
            # Dark files only go in the dark bundle.
            ("remove", "web_modern_ui/static/src/**/*.dark.scss"),
        ],
        "web.assets_frontend": [
            "web_modern_ui/static/src/scss/backend/fonts.scss",
            "web_modern_ui/static/src/scss/frontend/login.scss",
        ],
        # Dark mode: the web client loads these bundles when the
        # "color_scheme" cookie is "dark". The dark palette goes before the
        # light one, so its values win.
        "web.assets_web_dark": [
            (
                "before",
                "web_modern_ui/static/src/scss/variables/primary_variables.scss",
                "web_modern_ui/static/src/scss/variables/primary_variables.dark.scss",
            ),
            (
                "after",
                "web/static/lib/bootstrap/scss/_functions.scss",
                "web_modern_ui/static/src/scss/variables/bs_functions.dark.scss",
            ),
            "web_modern_ui/static/src/scss/backend/*.dark.scss",
        ],
        "web.assets_backend_lazy_dark": [
            (
                "before",
                "web_modern_ui/static/src/scss/variables/primary_variables.scss",
                "web_modern_ui/static/src/scss/variables/primary_variables.dark.scss",
            ),
            (
                "after",
                "web/static/lib/bootstrap/scss/_functions.scss",
                "web_modern_ui/static/src/scss/variables/bs_functions.dark.scss",
            ),
        ],
    },
    "images": ["static/description/banner.gif", "static/description/banner.png", "static/description/screenshot_1_home_en.png"],
    "installable": True,
    "auto_install": False,
    "application": False,
}
