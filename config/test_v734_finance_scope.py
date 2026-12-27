from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from finance.models import MemberContribution


class ContributionScopeTests(TestCase):
    def test_each_member_reads_only_their_own_rows(self):
        endpoint = reverse("api_v1:finance_my_contributions")
        actors = [get_user_model().objects.create_user(username=f"qa-scope-{i}") for i in range(2)]
        rows = [MemberContribution.objects.create(member=user, recorded_by=user, period_label="QA", title="QA", amount=10+i)
                for i, user in enumerate(actors)]

        self.assertEqual(self.client.get(endpoint).status_code, 401)
        for actor, expected in zip(actors, rows, strict=True):
            self.client.force_login(actor)
            response = self.client.get(endpoint)
            self.assertEqual(response.status_code, 200)
            self.assertEqual([(item["id"], item["amount"]) for item in response.json()["data"]],
                             [(expected.pk, expected.amount)])
            self.assertEqual(self.client.get(reverse("api_v1:finance_summary")).status_code, 403)
            self.client.logout()
