"""Cầu nối giữa dữ liệu, đăng nhập và cổng AI của Django với phần lõi aiassist.core."""
from __future__ import annotations

import json
import re
from typing import Any, Mapping, Sequence

from django.conf import settings
from django.utils import timezone

from events.models import Event, EventStatus, EventVisibility
from organization.models import Department as OrgDepartment
from organization.permissions import PermissionEngine
from organizing.models import Department as LegacyDepartment
from recruitment.models import RecruitmentRound

from .chatbot import normalize, prepare_query
from .core.agent import Agent
from .core.contracts import Actor, Message, ModelProvider, ModelReply, ToolCall
from .core.retrieval import Document, search as bm25_search
from .core.tools import Field, ReadTool, ToolRegistry
from .egress import DataClassification, max_classification
from .models import ClubKnowledge, KnowledgeVisibility
from .privacy import known_names, redact, sanitize_untrusted_input
from .services import RETRIEVAL_STOPWORDS, _ask_ai, available_knowledge


def build_server_actor(user) -> Actor:
    """Dựng người hỏi từ quyền thật phía máy chủ (PermissionEngine).
    Không bao giờ nhận mã người dùng, mã CLB hay quyền do trình khách gửi lên.
    """
    if not user or not getattr(user, "is_authenticated", False) or getattr(user, "is_locked", False):
        return Actor(
            user_id="guest:anon",
            club_id="kmg",
            permissions=frozenset({"public.read"}),
        )
    perms = {"public.read"}
    if PermissionEngine.authorize(user, "club.event.view_internal"):
        perms.update({"member.authenticated", "club.event.view_internal"})
    if PermissionEngine.authorize(user, "club.document.manage_confidential"):
        perms.add("club.document.manage_confidential")
    return Actor(
        user_id=f"user:{user.pk}",
        club_id="kmg",
        permissions=frozenset(perms),
    )


def _tool_list_public_events(actor: Actor, args: Mapping[str, Any]) -> list[dict]:
    """Tóm tắt chỉ đọc các sự kiện công khai đã mở, không có dữ liệu cá nhân."""
    now = timezone.now()
    qs = (
        Event.objects.filter(visibility=EventVisibility.PUBLIC)
        .exclude(status=EventStatus.DRAFT)
        .prefetch_related("ticket_types")
    )
    if args.get("upcoming_only", True):
        qs = qs.filter(starts_at__gte=now).order_by("starts_at")
    else:
        qs = qs.order_by("-starts_at")
    limit = int(args.get("limit", 5))
    results = []
    for ev in qs[:limit]:
        results.append({
            "id": ev.pk,
            "name": redact(ev.name),
            "status": ev.get_status_display(),
            "starts_at": timezone.localtime(ev.starts_at).strftime("%H:%M %d/%m/%Y"),
            "location": redact(ev.location),
            "tickets": [
                {
                    "name": tt.name,
                    "price": tt.price,
                    "remaining": tt.remaining,
                    "quota": tt.quota,
                }
                for tt in ev.ticket_types.all()
            ],
        })
    return results


_KB_PERMISSION_MAP = {
    KnowledgeVisibility.PUBLIC: "public.read",
    KnowledgeVisibility.INTERNAL: "club.event.view_internal",
    KnowledgeVisibility.CONFIDENTIAL: "club.document.manage_confidential",
}


def _kb_documents() -> list[tuple[ClubKnowledge, Document]]:
    """Dựng tài liệu tìm kiếm BM25 từ kho tri thức CLB đang dùng và đã duyệt, kèm mức quyền."""
    docs: list[tuple[ClubKnowledge, Document]] = []
    for item in available_knowledge(_KB_PERMISSION_MAP).order_by("priority", "-updated_at"):
        norm_text = prepare_query(f"{item.title} {item.keywords} {item.content}")
        perm = _KB_PERMISSION_MAP[item.visibility]
        docs.append((
            item,
            Document(
                source_id=f"kb:{item.pk}",
                club_id="kmg",
                text=norm_text,
                permission=perm,
            ),
        ))
    return docs


def retrieve_knowledge_bm25(query: str, actor: Actor | None = None, limit: int = 4) -> list[dict]:
    """Tìm trong kho tri thức CLB bằng BM25, lọc quyền trước rồi mới xếp hạng.
    Trả về danh sách rỗng khi không có từ khóa nào có nghĩa khớp.
    """
    safe_actor = actor if (isinstance(actor, Actor) and actor.is_valid()) else build_server_actor(None)
    norm_query = prepare_query(query)
    meaningful = {
        t for t in re.findall(r"\w+", norm_query)
        if len(t) >= 2 and t not in RETRIEVAL_STOPWORDS
    }
    if not meaningful:
        return []

    pairs = _kb_documents()
    if not pairs:
        return []
    by_id = {doc.source_id: item for item, doc in pairs}
    hits = bm25_search(safe_actor, [doc for _, doc in pairs], " ".join(sorted(meaningful)), limit=limit)
    out = []
    for hit in hits:
        item = by_id.get(hit.source_id)
        if item is None:
            continue
        out.append({
            "id": item.pk,
            "knowledge_id": item.knowledge_id,
            "title": sanitize_untrusted_input(redact(item.title)),
            "category": item.get_category_display(),
            "visibility": item.visibility,
            "snippet": sanitize_untrusted_input(redact(" ".join(item.content.split())[:350])),
            "score": round(hit.score, 4),
        })
    return out


def _tool_search_club_knowledge(actor: Actor, args: Mapping[str, Any]) -> list[dict]:
    return retrieve_knowledge_bm25(
        str(args["query"]),
        actor=actor,
        limit=int(args["limit"]),
    )


def _tool_get_club_overview(actor: Actor, args: Mapping[str, Any]) -> dict:
    """Công cụ chỉ đọc cho AI: danh sách Ban và đợt tuyển hiện tại, đã lược thông tin riêng."""
    org_depts = list(OrgDepartment.objects.filter(is_active=True, is_demo=False).order_by("display_order", "id")[:12])
    if org_depts:
        depts = [
            {"name": redact(d.name), "description": redact((d.short_description or d.description or "")[:160])}
            for d in org_depts
        ]
    else:
        depts = [
            {"name": redact(d.name), "description": redact((d.description or "")[:160])}
            for d in LegacyDepartment.objects.all().order_by("order", "id")[:12]
        ]
    rec = RecruitmentRound.current() or RecruitmentRound.next_upcoming()
    rec_info = None
    if rec:
        rec_info = {
            "name": redact(rec.name),
            "is_open": bool(rec.is_open),
            "opens_at": timezone.localtime(rec.opens_at).strftime("%d/%m/%Y"),
            "closes_at": timezone.localtime(rec.closes_at).strftime("%H:%M %d/%m/%Y"),
        }
    return {"departments": depts, "recruitment": rec_info}


def build_public_tool_registry() -> ToolRegistry:
    """Đăng ký các công cụ công khai: chỉ đọc và không có dữ liệu cá nhân."""
    registry = ToolRegistry(max_output_chars=8000)
    registry.register(ReadTool(
        name="list_public_events",
        description="Liệt kê các sự kiện công khai của CLB kèm lịch và số vé còn lại.",
        permission="public.read",
        fields={
            "upcoming_only": Field(kind="boolean", required=True),
            "limit": Field(kind="integer", minimum=1, maximum=10, required=True),
        },
        handler=_tool_list_public_events,
    ))
    registry.register(ReadTool(
        name="search_club_knowledge",
        description="Tìm thông tin chính thức trong Kho tri thức & FAQ của CLB bằng BM25.",
        permission="public.read",
        fields={
            "query": Field(kind="string", max_length=200, required=True),
            "limit": Field(kind="integer", minimum=1, maximum=6, required=True),
        },
        handler=_tool_search_club_knowledge,
    ))
    registry.register(ReadTool(
        name="get_club_overview",
        description="Lấy danh sách các Ban chuyên môn và thông tin đợt tuyển thành viên.",
        permission="public.read",
        fields={},
        handler=_tool_get_club_overview,
    ))
    return registry


class DjangoGatewayProvider(ModelProvider):
    """Bọc cổng _ask_ai của hệ thống để vòng lặp Agent của phần lõi dùng được."""

    def __init__(self, model: str | None = None):
        self.model = model or settings.AI_ASSISTANT_MODEL or settings.AI_MODEL
        self.highest_classification = DataClassification.PUBLIC.value

    @staticmethod
    def _classify_messages(messages: Sequence[Message]) -> str:
        highest = DataClassification.PUBLIC.value
        for msg in messages:
            if msg.role != "tool" or not msg.content:
                continue
            try:
                payload = json.loads(msg.content)
            except (TypeError, ValueError):
                continue
            if isinstance(payload, list):
                for item in payload:
                    if isinstance(item, dict) and item.get("visibility"):
                        highest = max_classification(highest, item["visibility"])
        return highest

    def complete(
        self,
        messages: Sequence[Message],
        tools: Sequence[Mapping[str, Any]],
    ) -> ModelReply:
        """Hỏi mô hình qua cổng AI chung và đọc lại kết quả: một câu trả lời hoặc danh sách công cụ cần gọi.
        Mức bảo mật của dữ liệu trong cuộc trò chuyện quyết định được gửi cho nhà cung cấp nào.
        """
        self.highest_classification = max_classification(
            self.highest_classification,
            self._classify_messages(messages),
        )
        serialized_msgs = [{"role": m.role, "content": m.content} for m in messages]
        prompt = (
            "Bạn là bộ điều phối công cụ chỉ đọc của KMG Club.\n"
            "Chỉ trả về JSON theo một trong hai dạng:\n"
            '1) Gọi công cụ: {"calls": [{"name": "ten_tool", "arguments": {...}}]}\n'
            '2) Trả lời cuối cùng (tiếng Việt có dấu, tối đa 4 câu, không markdown): {"answer": "..."}\n\n'
            f"CÔNG CỤ ĐƯỢC PHÉP:\n{json.dumps(list(tools), ensure_ascii=False)}\n\n"
            f"HỘI THOẠI:\n{json.dumps(serialized_msgs, ensure_ascii=False)}"
        )
        data = _ask_ai(prompt, model=self.model, classification=self.highest_classification)
        if not isinstance(data, dict):
            raise ValueError("Malformed gateway JSON payload")
        raw_calls = data.get("calls")
        if raw_calls:
            if not isinstance(raw_calls, list):
                raise ValueError("Invalid calls payload")
            parsed_calls = []
            for item in raw_calls:
                if not isinstance(item, dict):
                    raise ValueError("Invalid tool call item")
                name = item.get("name")
                args = item.get("arguments")
                if not isinstance(name, str) or not isinstance(args, Mapping):
                    raise ValueError("Invalid tool call fields")
                parsed_calls.append(ToolCall(name=name, arguments=dict(args)))
            return ModelReply(text="", calls=tuple(parsed_calls))
        return ModelReply(text=str(data.get("answer") or "").strip(), calls=())


def ask_with_foundation(question: str, user=None) -> dict | None:
    """Chạy Agent có giới hạn bước, với người hỏi do máy chủ xác định và công cụ công khai chỉ đọc.
    Trả về None khi không dùng được, rỗng hoặc lỗi để nơi gọi chuyển sang cách khác.
    """
    actor = build_server_actor(user)
    clean_question = sanitize_untrusted_input(redact((question or "").strip(), known_names(user)))[:500]
    if not clean_question:
        return None
    provider = DjangoGatewayProvider()
    agent = Agent(
        provider,
        build_public_tool_registry(),
        max_rounds=3,
        max_calls=5,
        max_context_chars=48000,
    )
    response = agent.answer(actor, clean_question)
    if response.status != "ok" or not response.text.strip():
        return None
    model = settings.AI_ASSISTANT_MODEL or settings.AI_MODEL
    text = " ".join(response.text.split())[:800]
    return {
        "intent": "ai",
        "source": "ai",
        "text": text,
        "links": [],
        "meta": {
            "model_name": model,
            "prompt_version": "foundation-0.2.1",
            "classification": provider.highest_classification,
        },
    }
