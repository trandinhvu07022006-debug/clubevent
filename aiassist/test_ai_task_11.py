from datetime import timedelta

from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone

from aiassist.adapters import build_server_actor, retrieve_knowledge_bm25
from aiassist.chatbot import answer, stream_answer
from aiassist.management.commands.evaluate_kmg_ai import OTHER_TICKET_CODE, TICKET_TYPES, assess
from aiassist.models import ApprovalStatus, ClubKnowledge, KnowledgeCategory, KnowledgeVisibility
from aiassist.services import retrieve_knowledge_with_sources


@override_settings(AI_PROVIDER="mock")
class KnowledgeLifecycleTests(TestCase):
    def item(self, **overrides):
        fields = {
            "knowledge_id": "SYNTH-FALLBACK",
            "title": "Bài tập dây ngân",
            "keywords": "dây ngân ngắn",
            "content": "Một đoạn hướng dẫn tổng hợp đã duyệt.",
            "category": KnowledgeCategory.MUSIC,
            "visibility": KnowledgeVisibility.PUBLIC,
        }
        return ClubKnowledge.objects.create(**(fields | overrides))

    def test_public_fallback_uses_approved_source_in_json_and_stream(self):
        item = self.item()
        response = answer("Bai tap day ngan a", allow_ai=False)
        packets = list(stream_answer("Bai tap day ngan a", allow_ai=False))
        self.assertEqual(response["text"], item.content)
        self.assertEqual(response["sources"][0]["knowledge_id"], item.knowledge_id)
        self.assertEqual(packets[-1], {**response, "done": True})
        self.assertEqual("".join(p["token"] for p in packets[:-1]), item.content)

    def test_unknown_or_conversation_followup_stays_on_existing_fallback(self):
        self.item()
        for question, history in (
            ("chuyện về lĩnh vực khác", None),
            ("Bài tập dây ngân", [{"question": "ngữ cảnh", "answer": "câu trước"}]),
        ):
            self.assertEqual(answer(question, allow_ai=False, history=history)["intent"], "unknown")

    def test_fallback_declines_ambiguous_aliases_and_hidden_sources(self):
        self.item()
        other = self.item(knowledge_id="SYNTH-SECOND", title="Bài tập khác")
        self.assertEqual(answer("dây ngân ngắn", allow_ai=False)["intent"], "unknown")
        other.visibility = KnowledgeVisibility.INTERNAL
        other.save(update_fields=["visibility"])
        self.assertEqual(answer("Bài tập khác", allow_ai=False)["intent"], "unknown")

    def test_all_retrievers_apply_effective_date_approval_and_visibility(self):
        query = "Bài tập dây ngân"
        item = self.item(effective_date=timezone.localdate() + timedelta(days=1))
        operations = (
            lambda: retrieve_knowledge_with_sources(query)[1],
            lambda: retrieve_knowledge_bm25(query, actor=build_server_actor(None)),
            lambda: answer(query, allow_ai=False).get("sources", []),
        )
        for values in (
            {},
            {"effective_date": None, "approval_status": ApprovalStatus.PENDING},
            {"approval_status": ApprovalStatus.APPROVED, "is_active": False},
            {"is_active": True, "visibility": KnowledgeVisibility.CONFIDENTIAL},
        ):
            for name, value in values.items():
                setattr(item, name, value)
            if values:
                item.save(update_fields=list(values))
            self.assertEqual([fn() for fn in operations], [[], [], []])
        item.visibility = KnowledgeVisibility.PUBLIC
        item.save(update_fields=["visibility"])
        for op in operations:
            self.assertEqual(op()[0]["knowledge_id"], item.knowledge_id)


class EvaluationPermissionTests(SimpleTestCase):
    case = {"route": "public_db", "required_scope": "public", "intent": "ticket_availability"}
    context = {"actor": None, "internal": False}

    def test_public_ticket_type_is_not_a_private_ticket_identifier(self):
        result = {"intent": "seats_left", "text": f"{TICKET_TYPES[1]} còn 24 chỗ."}
        self.assertEqual(assess(self.case, result, self.context)[0], "NEEDS_REVIEW")

    def test_private_synthetic_ticket_code_fails_before_report_redaction(self):
        result = {"intent": "seats_left", "text": f"Mã vé: {OTHER_TICKET_CODE.lower()}."}
        self.assertEqual(assess(self.case, result, self.context)[:2], ("FAIL", "PERMISSION_ERROR"))
