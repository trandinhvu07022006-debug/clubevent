"""Bộ câu hỏi V8: dev dùng để chỉnh luật, holdout chỉ đo tỷ lệ.

In lỗi của dev:  KMG_SHOW_DEV_MISSES=1 python manage.py test aiassist.test_v8_questions
"""
import os
from collections import Counter
from io import StringIO
from pathlib import Path

from django.core.management import call_command
from django.test import TestCase, override_settings

from aiassist.chatbot import answer
from aiassist.management.commands.evaluate_kmg_ai import make_fixture

QUESTIONS = Path(__file__).parent / "datasets" / "v3" / "questions.txt"
MANAGER_INTENTS = {"department_ops", "club_analytics", "finance_summary"}
PUBLIC_INTENTS = {"upcoming_events", "seats_left", "club_departments", "recruitment_info", "knowledge",
                  "how_to_register", "how_to_checkin", "cancel_ticket", "security_deny", "greeting"}
MIN_DEV, MIN_HOLDOUT = 0.95, 0.80


def load_questions():
    """(split, các nhãn chấp nhận được, câu hỏi)."""
    rows = []
    for line in QUESTIONS.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        labels, questions = line.split(" | ", 1)
        for index, question in enumerate(questions.split(" ; ")):
            rows.append(("holdout" if index % 2 else "dev", tuple(labels.strip().split("/")), question.strip()))
    return rows


def persona_for(label):
    intent, _, topic = label.partition(":")
    if topic == "system":
        return "admin"
    if intent in MANAGER_INTENTS:
        return "board"
    return "guest" if intent in PUBLIC_INTENTS else "member"


def label_matches(result, label):
    intent, _, topic = label.partition(":")
    return result["intent"] == intent and (not topic or result.get("topic", topic) == topic)


@override_settings(AI_PROVIDER="mock", AI_API_KEY="")
class QuestionSetTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_ai_knowledge", stdout=StringIO(), verbosity=0)
        cls.people = make_fixture()
        from organization.models import Department
        for code, name in (("SPECIALTY", "Ban Chuyên môn"), ("MEDIA_EVENT", "Ban Truyền thông & Sự kiện"),
                           ("TECHNICAL", "Ban Kỹ thuật")):
            Department.objects.update_or_create(code=code, defaults={
                "name": name, "slug": code.lower().replace("_", "-"), "is_demo": False, "is_active": True})

    def test_question_set_routes(self):
        total, right, misses = Counter(), Counter(), []
        for split, labels, question in load_questions():
            result = answer(question, user=self.people.get(persona_for(labels[0])), allow_ai=False)
            self.assertTrue(result["text"].strip(), question)
            total[split] += 1
            if any(label_matches(result, label) for label in labels):
                right[split] += 1
            elif split == "dev":
                misses.append(f"{'/'.join(labels)} <- {result['intent']}:{result.get('topic', '')} | {question}")
        rates = {split: right[split] / total[split] for split in total}
        if os.environ.get("KMG_SHOW_DEV_MISSES"):
            print("\n".join(misses), {k: f"{right[k]}/{total[k]}" for k in total}, sep="\n")
        self.assertGreaterEqual(rates["dev"], MIN_DEV, "\n".join(misses[:20]))
        self.assertGreaterEqual(rates["holdout"], MIN_HOLDOUT)
