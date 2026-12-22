"""Contracts for the Nhịp UI using temporary Django test data."""
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from accounts.models import Role, User
from organization.models import ClubMembership, Department, DepartmentMembership


class NhipInterfaceTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(username="nhip-test", full_name="KMG")
        self.client.force_login(self.user)

    def test_dashboard_access_and_decorative_vinyl(self):
        dashboard = reverse("pages:dashboard")
        self.assertNotContains(self.client.get(dashboard), reverse("social:feed"))
        self.user.role = Role.MEMBER
        self.user.save(update_fields=["role"])
        ClubMembership.objects.create(user=self.user, member_code="SYN-NHIP")
        group = Department.objects.create(code="SYN_NHIP", name="KMG", slug="syn-nhip")
        DepartmentMembership.objects.create(user=self.user, department=group)
        page = self.client.get(dashboard)
        self.assertContains(page, 'class="kmg-turntable" aria-hidden="true"', count=1)
        self.assertContains(page, 'class="kmg-vinyl"', count=1)
        self.assertNotContains(page, "data-nhip-record")
        self.assertContains(page, reverse("social:feed"))
        self.assertContains(page, 'id="sidebarCollapseBtn"', count=1)
        self.assertNotContains(page, reverse("admin:index") + '"')

    def test_preferences_have_an_entry_and_round_trip(self):
        url = reverse("notifications:update_preferences")
        inbox = reverse("notifications:list")
        self.assertContains(self.client.get(inbox), f'action="{url}"')
        response = self.client.post(url, {"email_important": "1", "web_push_enabled": "1"})
        self.assertRedirects(response, inbox)
        pref = self.client.get(inbox).context["preference"]
        self.assertTrue(pref.email_important and pref.web_push_enabled)
        self.assertFalse(pref.email_task_deadline or pref.email_event_rsvp)

    def test_music_profile_reachable_and_protected(self):
        api = reverse("aiassist:music_profile_api")
        page = self.client.get(reverse("aiassist:chat"))
        self.assertContains(page, f'action="{api}"')
        self.assertContains(page, 'data-bs-target="#musicProfile"')
        self.assertEqual(self.client.get(api).status_code, 200)
        self.client.logout()
        self.assertIn(self.client.get(api).status_code, (302, 401, 403))
        response = self.client.post(reverse("notifications:update_preferences"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("next=", response.url)
