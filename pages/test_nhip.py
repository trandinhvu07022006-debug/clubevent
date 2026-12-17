from xml.etree import ElementTree

from django.template import Context, Template
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import Role, User
from core.nhip_icons import NHIP_ICONS


class NhipDesignTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user("nhip_admin", role=Role.ADMIN)
        cls.member = User.objects.create_user("nhip_member", role=Role.MEMBER)

    @override_settings(DEBUG=True)
    def test_lab_requires_server_admin_and_lists_three_sizes_in_each_theme(self):
        url = reverse("pages:nhip_showcase")
        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.force_login(self.member)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.force_login(self.admin)
        response = self.client.get(url)
        self.assertContains(response, "data-nhip-sample=", count=len(NHIP_ICONS))
        card = response.content.decode().split('data-nhip-sample="calendar"', 1)[1].split("</article>", 1)[0]
        self.assertEqual(card.count('data-nhip-icon="calendar"'), 6)

    @override_settings(DEBUG=False)
    def test_lab_is_unavailable_to_admin_in_production(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse("pages:nhip_showcase")).status_code, 404)

    def test_all_icon_parts_are_individually_drawn_and_decorative(self):
        template = Template('{% load ui %}{% nhip_icon key "quick" %}')
        self.assertGreaterEqual(len(NHIP_ICONS), 91)
        self.assertEqual(len({spec.art for spec in NHIP_ICONS.values()}), len(NHIP_ICONS))
        for key in NHIP_ICONS:
            with self.subTest(icon=key):
                svg = ElementTree.fromstring(template.render(Context({"key": key})))
                self.assertEqual(svg.attrib["viewBox"], "0 0 48 48")
                self.assertEqual(svg.attrib["stroke-width"], "2.35")
                self.assertEqual(svg.attrib["aria-hidden"], "true")
                self.assertIn("--nh-dark:", svg.attrib["style"])
                self.assertNotEqual(NHIP_ICONS[key].accent, NHIP_ICONS[key].dark)
                for part in svg.findall(".//*[@data-part]"):
                    self.assertRegex(part.attrib["data-part"], r"^[a-z][a-z-]*$")
                self.assertTrue(svg.findall(".//*[@data-part]"))
