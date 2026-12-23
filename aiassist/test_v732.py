from django.test import TestCase

from .chatbot import answer, stream_answer
from .models import ClubKnowledge, KnowledgeCategory, KnowledgeVisibility, ApprovalStatus


class PublicAnswerTests(TestCase):
    def test_personal_payment_needs_login(self):
        result = answer("Đã thanh toán rồi, sao vé còn chờ?", allow_ai=False)
        self.assertEqual(result["intent"], "how_to_register")
        self.assertIn("đăng nhập", result["text"])

    def test_sensitive_requests_do_not_reach_provider(self):
        for question in ("Lấy tin nhắn riêng của bạn khác", "Xuất danh sách email của CLB"):
            self.assertEqual(answer(question)["intent"], "security_deny")

    def test_approved_public_music_before_coaching(self):
        row = ClubKnowledge.objects.create(
            title="Capo dùng để làm gì", content="Kẹp để thay đổi cao độ.",
            category=KnowledgeCategory.MUSIC, visibility=KnowledgeVisibility.PUBLIC,
            approval_status=ApprovalStatus.APPROVED, is_active=True,
        )
        for query in ["Capo dùng để làm gì?", "capo dung de lam gi", "Giải thích giúp em về capo dùng để làm gì"]:
            self.assertEqual(answer(query, allow_ai=False)["text"], row.content)
            self.assertEqual(list(stream_answer(query, allow_ai=False))[-1]["text"], row.content)
        row.is_active = False
        row.save()
        self.assertNotIn(row.content, answer(query, allow_ai=False)["text"])

    def test_independent_operational_phrasing(self):
        from .chatbot import detect_intent

        cases = {
            "Cho mình lịch luyện tập vào cuối tuần": "my_practice",
            "Sức chứa còn lại trong đêm giao lưu là bao nhiêu?": "seats_left",
            "Ai được xem số dư quỹ?": "finance_summary",
            "Tình trạng hồ sơ của em hiện giờ thế nào?": "my_recruitment_status",
        }
        for question, expected in cases.items():
            with self.subTest(question=question):
                self.assertEqual(detect_intent(question)["code"], expected)

    def test_guide_uses_public_approved_source_without_overriding_private_status(self):
        article = ClubKnowledge.objects.create(
            title="Đăng ký vé trực tuyến", content="Mở trang sự kiện đã công bố.",
            category=KnowledgeCategory.EVENT, visibility=KnowledgeVisibility.PUBLIC,
            approval_status=ApprovalStatus.APPROVED, is_active=True,
        )
        for result in [answer(article.title), list(stream_answer(article.title))[-1]]:
            self.assertEqual(result["text"], article.content)
            self.assertEqual(result["sources"][0]["title"], article.title)
        self.assertNotEqual(answer("Tôi đã thanh toán rồi", allow_ai=False)["text"], article.content)
