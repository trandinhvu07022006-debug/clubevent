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

    def test_instrument_names_do_not_match_prepositions_or_parts_of_words(self):
        from .music_tutor import answer_music_or_companion

        for text in ("Trong khuôn viên trường", "Cổng thông tin trong khoa", "Lịch trong tuần"):
            self.assertIsNone(answer_music_or_companion(text))
        for text in ("Tập trống với bass", "Luyện thanh trước giờ học", "Em cần tập lấy hơi"):
            self.assertEqual(answer_music_or_companion(text)["intent"], "music_tutor")

    def test_specific_technique_and_safety_before_general_instrument(self):
        from .music_tutor import answer_music_or_companion
        cases = [
            ("Tập piano hai tay từ đâu?", "tay trái"),
            ("Mình chơi guitar hay chạy nhịp", "phách"),
            ("Luyện hát bè cho tiết mục đôi", "đường bè"),
            ("Đang khàn tiếng thì có hát bè được không?", "dừng luyện thanh"),
            ("Loa có mùi khét khi ghép band", "ngắt nguồn"),
        ]
        for question, required in cases:
            with self.subTest(question=question):
                self.assertIn(required, answer_music_or_companion(question)["text"])

    def test_coaching_and_draft_are_not_personal_queries(self):
        for question, expected in [
            ("Mình nhút nhát nên ngại làm quen ở lớp nhạc", "student_companion"),
            ("Soạn kế hoạch truyền thông tháng tới", "draft"),
            ("Lập lộ trình học guitar trong 30 ngày", "music_tutor"),
            ("Vai trò của bass trong band nhỏ", "music_tutor"),
            ("Cần làm gì trước tổng duyệt tiết mục?", "music_tutor"),
        ]:
            self.assertEqual(answer(question, allow_ai=False)["intent"], expected)
            self.assertEqual(list(stream_answer(question, allow_ai=False))[-1]["intent"], expected)

    def test_music_tech_article_must_be_public_approved_and_unambiguous(self):
        row = ClubKnowledge.objects.create(
            knowledge_id="MUSIC-QA", title="Looper là gì và cách dùng", content="Thu và lặp một đoạn nhạc.",
            category=KnowledgeCategory.TECH, visibility=KnowledgeVisibility.PUBLIC,
            approval_status=ApprovalStatus.APPROVED, is_active=True,
        )
        query = "Looper là gì?"
        from .chatbot import _unanswered
        self.assertEqual(_unanswered(query, None, None, music_only=True)["text"], row.content)
        row.is_active = False
        row.save()
        self.assertEqual(_unanswered(query, None, None, music_only=True)["intent"], "unknown")
