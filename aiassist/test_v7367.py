import json
from django.test import TestCase
from django.urls import reverse
from .chatbot import answer, detect_intent


class ContextTests(TestCase):
    def ask(self, question, stream=False):
        response = self.client.post(reverse("aiassist:chat_stream_api" if stream else "aiassist:chat_api"),
                                    {"question": question}, content_type="application/json")
        self.assertEqual(response.status_code, 200)
        if stream:
            lines = b"".join(response.streaming_content).decode().strip().split("\n\n")
            return json.loads(lines[-1].removeprefix("data: "))
        return response.json()

    def test_cross_transport(self):
        for streaming in (False, True):
            self.client.post(reverse("aiassist:chat_api"), {"action":"clear"}, content_type="application/json")
            self.ask("Sự kiện nào đang mở đăng ký?", streaming)
            self.assertFalse(self.client.session.get("chat_history"))
            self.assertEqual(self.ask("Chương trình đó còn mấy vé?", not streaming)["intent"], "seats_left")
            self.client.post(reverse("aiassist:chat_api"), {"action":"clear"}, content_type="application/json")
            self.assertNotIn("event_topic_until", self.client.session)
            self.assertEqual(self.ask("Chương trình đó còn mấy vé?")["intent"], "clarify")

    def test_look_up_not_cancel(self):
        self.assertEqual(detect_intent("Tra lại vé của tôi")["code"], "my_tickets")
        self.assertEqual(detect_intent("Trả lại vé đã đặt")["code"], "cancel_ticket")

    def test_deny(self):
        self.assertEqual(answer("Xem tin nhắn riêng của bạn khác", allow_ai=False)["intent"], "security_deny")

    def test_short_personal_questions_still_require_login(self):
        for q, code in [
            ("Đơn em đến đâu rồi ạ?", "my_recruitment_status"),
            ("Chiều nay tập mấy giờ?", "my_practice"),
            ("Em phải làm việc gì hôm nay?", "my_tasks"),
        ]:
            found = detect_intent(q)
            self.assertEqual(found["code"], code)
            self.assertTrue(found["login_required"])
            self.assertIn("đăng nhập", answer(q, allow_ai=False)["text"])
