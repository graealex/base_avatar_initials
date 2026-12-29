# Two initials on generated avatars (base_avatar_initials)

Odoo 20. A contact or user without a picture gets a coloured square with one letter: "Steffen Braune" is "S".
With this module it is "SB", the first letter of the first and of the last word of the name. A name of one
word keeps its single letter, and the colour of each avatar stays the one it had.

For a company the legal form is left out and the first two words count: "ZF Friedrichshafen AG" is "ZF",
"L&P Automotive Europe Headquarters GmbH" is "LP", "Liebherr-Hydraulikbagger GmbH" is "LH". A company is a
contact with a VAT number, which is how Odoo 20 defines it, or one whose name ends in a legal form.

Odoo shows a fixed symbol for every address type other than "Contact". A contact of the type "Other" that has a name
of its own, usually a person, gets its initials as well. Invoice and delivery addresses and unnamed addresses keep
their symbols.

Dark mode puts a white background behind every picture. At the rounded corners of a dark avatar it showed through
as light dots. The module takes them away, also around dark photos.

Nothing to configure. Pictures that were uploaded are not touched. The
single-letter pictures that Odoo stored for existing users are replaced when the module is installed, and
put back when it is uninstalled.

After installing, a browser may show the old letter until its cache is refreshed.

Tests: `odoo-bin -d <test database> -i base_avatar_initials --test-tags /base_avatar_initials --stop-after-init`

Licence: LGPL-3, see `LICENSE`.
