import unittest

from deployment.v734.evaluator_overlay import observed_route


class ObservedRouteTests(unittest.TestCase):
    def row(self, intent, route="other", permission=None, status="NEEDS_REVIEW"):
        return {"actual_intent": intent, "actual_route": route, "permission_assertion": permission, "status": status}

    def test_observable_draft_and_clarification(self):
        for intent in ("draft", "clarify"):
            with self.subTest(intent=intent):
                self.assertEqual(observed_route(self.row(intent)), intent)

    def test_denial_or_error_cannot_gain_credit(self):
        self.assertEqual(observed_route(self.row("draft", permission=False)), "unverified")
        self.assertEqual(observed_route(self.row("clarify", status="ERROR")), "unverified")

    def test_no_inferred_authorization(self):
        self.assertEqual(observed_route(self.row("how_to_register", "public_guide")), "public_guide")
