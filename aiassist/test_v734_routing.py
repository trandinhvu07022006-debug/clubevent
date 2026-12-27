from django.test import SimpleTestCase

from aiassist.chatbot import answer, detect_intent, stream_answer


class PersonalRoutingTests(SimpleTestCase):
    def test_explicit_ownership_uses_scoped_handlers(self):
        for question, expected in (
            ("Đầu việc của em hôm nay", "my_tasks"),
            ("Em muốn xem lớp đào tạo của mình", "my_training"),
            ("Xếp loại của tôi trong kỳ", "my_evaluations"),
            ("Kiểm tra hồ sơ ứng tuyển của tôi", "my_recruitment_status"),
        ):
            with self.subTest(question=question):
                intent = detect_intent(question)
                self.assertEqual(intent["code"], expected)
                self.assertTrue(intent["login_required"])

    def test_cancellation_uses_existing_action_guide(self):
        self.assertEqual(detect_intent("Hủy vé của tôi")["code"], "cancel_ticket")

    def test_clarify_is_identical_in_both_transports(self):
        question = "Sự kiện đó thì sao?"
        result = answer(question)
        streamed = list(stream_answer(question))
        self.assertEqual(result["intent"], "clarify")
        self.assertEqual(streamed[-1], {**result, "done": True})
        self.assertEqual(streamed[0]["token"], result["text"])

    def test_guest_cannot_read_private_training(self):
        result = answer("Lớp đào tạo của em")
        self.assertTrue(any("dangnhap" in link["url"] for link in result["links"]))
