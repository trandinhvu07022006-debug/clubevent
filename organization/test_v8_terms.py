from datetime import timedelta

from django.utils import timezone

from operations.test_phase2_operations import Phase2OperationsBase
from organization.models import Appointment
from organization.permissions import PermissionEngine


class TermBoundaryTests(Phase2OperationsBase):
    def test_future_chair_term_is_not_effective(self):
        term = Appointment.objects.get(user=self.chairman, is_active=True)
        term.started_at = timezone.now() + timedelta(days=2)
        term.save(update_fields=["started_at"])
        self.assertFalse(term.is_currently_effective)
        self.assertEqual(PermissionEngine.get_active_appointments(self.chairman), [])
