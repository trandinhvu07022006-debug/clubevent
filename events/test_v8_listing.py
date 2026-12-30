"""Danh sách sự kiện đưa sự kiện gần nhất lên đầu, không để sự kiện sắp diễn ra rơi sang trang sau."""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from .models import Event, EventStatus


class NearestFirstTests(TestCase):
    def test_next_event_leads_and_finished_ones_follow(self):
        owner = get_user_model().objects.create_user(username="nguoitao", password="x")
        now = timezone.now()

        def add(name, days, status=EventStatus.OPEN):
            start = now + timedelta(days=days)
            Event.objects.create(name=name, location="Hội trường", starts_at=start, ends_at=start + timedelta(hours=2),
                                 register_deadline=start, status=status, created_by=owner)
        add("Cuối tháng", 30)
        add("Tối mai", 1)
        add("Đã huỷ", 5, EventStatus.CANCELLED)
        add("Tuần trước", -7)
        add("Tháng trước", -30, EventStatus.DONE)
        add("Đang diễn", -1 / 24)
        names = [event.name for event in self.client.get("/sukien/").context["events"]]
        self.assertEqual(names, ["Đang diễn", "Tối mai", "Cuối tháng", "Đã huỷ", "Tuần trước", "Tháng trước"])
