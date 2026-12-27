import re

from odoo import api, models
from odoo.tools import BinaryBytes, html_escape

from odoo.addons.base.models.avatar_mixin import get_random_ui_color_from_seed

# An avatar as written by Odoo's ``_avatar_generate_svg`` or by this module.
GENERATED_AVATAR_RE = re.compile(
    rb'^<\?xml version="1\.0" encoding="UTF-8" \?>'
    rb'<svg height="180" width="180" xmlns="http://www\.w3\.org/2000/svg" xmlns:xlink="http://www\.w3\.org/1999/xlink">'
    rb'<rect fill="#[0-9A-Fa-f]{6}" height="180" width="180"/>'
    rb'<text fill="#ffffff" font-size="\d+" text-anchor="middle" x="90" y="\d+" font-family="sans-serif">[^<]{1,16}</text>'
    rb"</svg>\s*$"
)


class AvatarMixin(models.AbstractModel):
    _inherit = "avatar.mixin"

    def _avatar_words(self):
        return [word for word in (self[self._avatar_name_field] or "").split() if word[0].isalnum()]

    def _avatar_initials(self):
        """First letter of the first and of the last word of the name, as Odoo
        does it for chat avatars. A single word gives a single letter."""
        words = self._avatar_words()
        if not words:
            return ""
        return (words[0][0] + (words[-1][0] if len(words) > 1 else "")).upper()

    def _avatar_generate_svg(self):
        initials = self._avatar_initials()
        if len(initials) < 2 or self.env.context.get("avatar_single_initial"):
            return super()._avatar_generate_svg()
        # same colour as the single-letter avatar of Odoo, smaller letters
        name = self[self._avatar_name_field]
        bgcolor = get_random_ui_color_from_seed(
            f"{name}{self.create_date.timestamp() if self.create_date else ''}"
        )
        text = html_escape(initials)
        return BinaryBytes((
            '<?xml version="1.0" encoding="UTF-8" ?>'
            '<svg height="180" width="180" xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink">'
            f'<rect fill="{bgcolor}" height="180" width="180"/>'
            f'<text fill="#ffffff" font-size="80" text-anchor="middle" x="90" y="119" font-family="sans-serif">{text}</text>'
            '</svg>'
        ).encode(), filename=f"avatar_{initials}.svg")

    @api.model
    def _avatar_regenerate_stored(self):
        """Regenerate the avatars that Odoo stored as pictures.

        Odoo writes a generated avatar into the picture of new internal users
        (and employees). Those stored pictures do not change by themselves, so
        they are replaced here. Uploaded pictures are not touched.

        :return: number of replaced pictures
        """
        replaced = 0
        for model in self.env.values():
            field = model._fields.get("image_1920")
            if (
                model._abstract
                or not model._auto
                or not field
                or not field.store
                or not hasattr(model, "_avatar_generate_svg")
            ):
                continue
            records = model.sudo().with_context(active_test=False, bin_size=False).search(
                [("image_1920", "!=", False)]
            )
            for record in records:
                image = record.image_1920
                if not image or not record[record._avatar_name_field]:
                    continue
                if GENERATED_AVATAR_RE.match(image.content):
                    record.image_1920 = record._avatar_generate_svg()
                    replaced += 1
        return replaced


# Legal forms that are not part of a company's name, compared without dots and
# in lower case. The first word of a name is never taken for a legal form.
LEGAL_FORMS = frozenset({
    "gmbh", "mbh", "ag", "kg", "kgaa", "se", "ug", "ohg", "gbr", "ek", "eg", "ev", "co", "cie",
    "ltd", "limited", "plc", "llp", "inc", "llc", "corp", "corporation",
    "sa", "sas", "sarl", "srl", "spa", "bv", "nv", "ab", "as", "oy", "aps", "sl", "sro", "kft",
})
# Forms that mark a contact without a VAT number as a company. The short ones
# only count when written in capitals, so that a surname is not taken for one.
COMPANY_MARKERS = frozenset({"gmbh", "mbh", "kgaa", "ohg", "gbr", "ltd", "limited", "plc", "inc", "llc", "corp"})
COMPANY_MARKERS_UPPER = frozenset({"AG", "KG", "SE", "UG", "SA", "SAS", "BV", "NV"})


def _legal_form(word):
    return word.replace(".", "").rstrip(",;").lower()


class ResPartner(models.Model):
    _inherit = "res.partner"

    def _compute_avatar(self, avatar_field, image_field):
        """Odoo only generates an avatar for the address type "Contact" and shows a fixed
        icon for every other type. A contact of the type "Other" that carries a name of
        its own is a person (or a department) like any contact and gets its initials;
        invoice and delivery addresses and unnamed addresses keep Odoo's icons."""
        named_other = self.filtered(
            lambda partner: partner.type == "other"
            and partner.id
            and partner.name
            and not partner[image_field]
            and not any(not user.share for user in partner.user_ids)
        )
        super(ResPartner, self - named_other)._compute_avatar(avatar_field, image_field)
        for partner in named_other:
            partner[avatar_field] = partner._avatar_generate_svg()

    def _avatar_is_company_name(self):
        """Odoo 20 only calls a contact a company when it has a VAT number; a
        name that ends in a legal form is treated as a company here as well."""
        if self.is_company:
            return True
        words = (self.name or "").split()
        if len(words) < 2:
            return False
        last = words[-1]
        return _legal_form(last) in COMPANY_MARKERS or last.replace(".", "") in COMPANY_MARKERS_UPPER

    def _avatar_initials(self):
        if not self._avatar_is_company_name():
            return super()._avatar_initials()
        # "L&P Automotive" counts as L, P, Automotive
        words = [
            part
            for word in (self.name or "").split()
            for part in re.split(r"[&+]", word)
            if part and part[0].isalnum()
        ]
        words = [word for index, word in enumerate(words) if index == 0 or _legal_form(word) not in LEGAL_FORMS]
        if len(words) == 1:
            # a single hyphenated word: "Liebherr-Hydraulikbagger" counts as two
            parts = [part for part in words[0].split("-") if part and part[0].isalnum()]
            if len(parts) > 1:
                words = parts
        return "".join(word[0] for word in words[:2]).upper()
