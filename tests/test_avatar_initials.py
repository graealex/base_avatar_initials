import base64

from odoo.tests import TransactionCase, tagged
from odoo.tools import BinaryBytes

PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
)


@tagged("post_install", "-at_install")
class TestAvatarInitials(TransactionCase):
    def _letters(self, record, field="avatar_128"):
        content = record[field].content.decode()
        return content.split('font-family="sans-serif">')[1].split("</text>")[0]

    def _contact(self, name, **vals):
        return self.env["res.partner"].create(dict({"name": name, "type": "contact"}, **vals))

    def test_initials(self):
        for name, expected in [
            ("Steffen Braune", "SB"),
            ("Axel Sauerzapf-Haupt", "AS"),
            ("  hans   peter  müller ", "HM"),
            ("Eva (extern) Klein", "EK"),
            ("Cher", "C"),
            ("ørsted & söhne", "ØS"),
        ]:
            self.assertEqual(self._letters(self._contact(name)), expected, name)

    def test_single_word_is_the_avatar_of_odoo(self):
        partner = self._contact("Cher")
        stock = partner.with_context(avatar_single_initial=True)._avatar_generate_svg()
        self.assertEqual(partner.avatar_128.content, stock.content)

    def test_same_colour_as_before(self):
        partner = self._contact("Steffen Braune")
        stock = partner.with_context(avatar_single_initial=True)._avatar_generate_svg().content.decode()
        colour = stock.split('<rect fill="')[1][:7]
        self.assertIn(f'<rect fill="{colour}"', partner.avatar_128.content.decode())

    def test_companies(self):
        """Legal forms are left out, then the first two words count."""
        for name, expected in [
            ("Liebherr-Hydraulikbagger GmbH", "LH"),
            ("ZF Friedrichshafen AG", "ZF"),
            ("Milano Medien GmbH", "MM"),
            ("Kistler Instrumente AG", "KI"),
            ("Freudenberg Process Seals GmbH & Co. KG", "FP"),
            ("Continental Automotive Technologies GmbH", "CA"),
            ("Continental Aftermarket & Services GmbH", "CA"),
            ("L&P Automotive Europe Headquarters GmbH", "LP"),
            ("AS-International Association", "AA"),
            ("AUMOVIO", "A"),
            ("H+H Bau GmbH", "HH"),
            ("SE Tylose GmbH & Co. KG", "ST"),
            ("Müller GmbH", "M"),
        ]:
            # Odoo 20: a contact is a company when it has a VAT number
            company = self.env["res.partner"].create({"name": name, "vat": "DE123456789"})
            self.assertTrue(company.is_company)
            self.assertEqual(self._letters(company), expected, name)

    def test_company_without_vat_number(self):
        """A name that ends in a legal form is a company also without a VAT number."""
        for name, expected in [
            ("Milano Medien GmbH", "MM"),
            ("Liebherr-Hydraulikbagger GmbH", "LH"),
            ("Kistler Instrumente AG", "KI"),
            ("3st Kommunikation", "3K"),
            ("Lena Ag", "LA"),
            ("Kim Se", "KS"),
        ]:
            partner = self._contact(name)
            self.assertFalse(partner.is_company)
            self.assertEqual(self._letters(partner), expected, name)

    def test_addresses_and_pictures_are_left_alone(self):
        company = self.env["res.partner"].create({"name": "Milano Medien GmbH", "vat": "DE123456789"})
        address = self.env["res.partner"].create({"name": "Lager Nord", "type": "delivery", "parent_id": company.id})
        self.assertNotIn(b"<svg", address.avatar_128.content[:200])
        partner = self._contact("Steffen Braune", image_1920=BinaryBytes(PNG))
        self.assertEqual(partner.avatar_1920.content, partner.image_1920.content)

    def test_new_user_gets_two_letters_stored(self):
        user = self.env["res.users"].create({"name": "Ariel Engelen", "login": "ariel.engelen.test"})
        self.assertEqual(self._letters(user.partner_id, "image_1920"), "AE")

    def test_regenerate_stored_avatars(self):
        """The single-letter picture of an existing user is replaced, a real picture is not."""
        Mixin = self.env["avatar.mixin"]
        old = self._contact("Steffen Braune")
        old.image_1920 = old.with_context(avatar_single_initial=True)._avatar_generate_svg()
        self.assertEqual(self._letters(old, "image_1920"), "S")
        photo = self._contact("Anna Beispiel", image_1920=BinaryBytes(PNG))
        before = photo.image_1920.content

        self.assertGreaterEqual(Mixin._avatar_regenerate_stored(), 1)
        self.assertEqual(self._letters(old, "image_1920"), "SB")
        self.assertEqual(photo.image_1920.content, before)

        # what the uninstall hook does
        Mixin.with_context(avatar_single_initial=True)._avatar_regenerate_stored()
        self.assertEqual(self._letters(old, "image_1920"), "S")

    def test_named_contact_of_type_other(self):
        company = self._contact("Beispiel Technik GmbH", is_company=True)
        person = self.env["res.partner"].create({"name": "Michael Gorissen", "type": "other", "parent_id": company.id})
        self.assertEqual(self._letters(person), "MG")
        person.image_1920 = BinaryBytes(PNG)
        self.assertFalse(person.avatar_128.content.startswith(b"<?xml"))

    def test_addresses_keep_the_icons_of_odoo(self):
        company = self._contact("Beispiel Technik GmbH", is_company=True)
        for vals in ({"type": "other"}, {"type": "invoice", "name": "Postfach 12"}, {"type": "delivery", "name": "Tor 2"}):
            address = self.env["res.partner"].create(dict(vals, parent_id=company.id))
            self.assertFalse(address.avatar_128.content.startswith(b"<?xml"), vals)
