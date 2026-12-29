{
    "name": "Two Initials on Generated Avatars",
    "summary": "Contacts and users without a picture show two initials instead of a single letter",
    "version": "20.0.1.1.1",
    "category": "Hidden/Tools",
    "author": "Milano Medien GmbH",
    "license": "LGPL-3",
    "depends": ["base", "web"],
    "data": [],
    "assets": {
        "web.assets_web_dark": [
            "base_avatar_initials/static/src/scss/avatar_backdrop.dark.scss",
        ],
    },
    "post_init_hook": "post_init_hook",
    "uninstall_hook": "uninstall_hook",
    "installable": True,
    "application": False,
}
