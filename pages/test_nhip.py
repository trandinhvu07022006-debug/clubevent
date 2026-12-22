from pathlib import Path
import re
from xml.etree import ElementTree

from django.conf import settings
from django.contrib.staticfiles import finders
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
    def test_lab_requires_server_admin_and_lists_three_sizes_in_dark_theme(self):
        url = reverse("pages:nhip_showcase")
        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.force_login(self.member)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.force_login(self.admin)
        response = self.client.get(url)
        self.assertContains(response, "data-nhip-sample=", count=len(NHIP_ICONS))
        card = response.content.decode().split('data-nhip-sample="calendar"', 1)[1].split("</article>", 1)[0]
        self.assertEqual(card.count('data-nhip-icon="calendar"'), 3)

    def test_stage_login_keeps_recovery_and_has_no_icons_in_card_or_login_links(self):
        url = reverse("accounts:login")
        response = self.client.get(url)
        self.assertContains(response, reverse("accounts:password_reset"))
        self.assertContains(response, reverse("accounts:register"))
        self.assertContains(response, "css/kmg-stage.css")
        html = response.content.decode()
        card = html.split('class="auth-wrap stage-login"', 1)[1].split("</form>", 1)[0]
        self.assertNotIn("<svg", card)
        links = re.findall(r'<a [^>]*href="' + re.escape(url) + r'"[^>]*>(.*?)</a>', html, re.S)
        self.assertTrue(links)
        for link in links:
            self.assertNotIn("<svg", link)
        self.assertTrue(finders.find("img/kmg-score.svg"))

    @override_settings(DEBUG=True)
    def test_stage_lab_renders_all_illustrations_in_dark_theme(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("pages:nhip_showcase"))
        files = (Path(settings.BASE_DIR) / "templates" / "partials" / "stage").glob("*.html")
        keys = {file.stem for file in files}
        self.assertEqual(len(keys), 24)
        self.assertEqual(set(response.context["stage_icons"]), keys)
        for key in keys:
            sample = response.content.decode().split(f'data-stage-sample="{key}"', 1)[1].split("</article>", 1)[0]
            self.assertEqual(sample.count('class="stage-mark '), 1)
            self.assertEqual(sample.count('aria-hidden="true"'), 1)
            self.assertIn('data-nhip-theme="dark"', sample)
            self.assertNotIn('data-nhip-theme="light"', sample)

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
