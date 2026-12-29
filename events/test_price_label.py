from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from events.models import Event, TicketType


class PriceLabelTests(TestCase):
    def label(self, *prices):
        start = timezone.now() + timedelta(days=3)
        event = Event.objects.create(name="Đêm nhạc", starts_at=start, ends_at=start + timedelta(hours=2), location="Hội trường", register_deadline=start)
        for n, price in enumerate(prices):
            TicketType.objects.create(event=event, name=f"Loại {n}", price=price, quota=5)
        return event.price_label

    def test_card_price_matches_the_tickets(self):
        self.assertEqual(self.label(), "Chưa mở bán")
        self.assertEqual(self.label(0, 0), "Miễn phí")
        self.assertEqual(self.label(50_000), "50.000đ")
        self.assertEqual(self.label(0, 100_000, 50_000), "Vé bán từ 50.000đ")
