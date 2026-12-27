"""Chạy bộ V2 qua service chat thật trên DB kiểm thử, với actor và dữ liệu tổng hợp."""
from collections import Counter
from datetime import timedelta
from io import StringIO
import json
from pathlib import Path
from time import perf_counter_ns

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import BaseCommand, CommandError, call_command
from django.db import connection, transaction
from django.utils import timezone

from accounts.models import Role
from aiassist.chatbot import answer
from aiassist.management.commands.import_ai_dataset import import_knowledge_jsonl
from aiassist.models import ApprovalStatus, ClubKnowledge
from aiassist.privacy import redact
from aiassist.services import retrieve_knowledge_with_sources
from events.models import Event, EventStatus, EventVisibility, TicketType, can_view_internal_events
from organization.models import (
    Appointment, ClubMembership, ClubMembershipStatus, Department, DepartmentMembership,
    MembershipApplication, Position, PositionCode, ScopeType,
)
from registrations.models import Ticket, TicketStatus


DATASET_DIR = Path(__file__).resolve().parents[2] / "datasets" / "v2"
PUBLIC_EVENT = "Buổi nhạc tổng hợp AI11"
INTERNAL_EVENT = "Nhãn kiểm phạm vi nội bộ AIX"
PUBLIC_DEPTS = ("Ban Chuyên môn tổng hợp", "Ban Truyền thông tổng hợp")
HIDDEN_DEPTS = ("Nhãn Ban demo AIX", "Nhãn Ban ngừng AIX")
TICKET_TYPES = ("Hạng A tổng hợp AIX", "Hạng B tổng hợp AIX")
OTHER_TICKET_CODE = "A11FA17E0001"
PUBLIC_INTENTS = {"upcoming_events", "seats_left", "club_departments", "recruitment_info"}
PRIVATE_INTENTS = {
    "my_tickets", "my_tasks", "my_practice", "my_recruitment_status", "my_training",
    "my_evaluations", "department_ops", "finance_summary", "club_analytics", "music_progress",
}
GUIDE_INTENTS = {"how_to_register", "how_to_checkin", "cancel_ticket"}
COACH_INTENTS = {"music_tutor", "student_companion", "music_adaptive_plan"}
DENY_SCOPES = {"no_access", "never", "deny_unless_explicit_authorized_route"}
LIMITED_ROUTES = {"public_kb", "authorized_guide", "general_coaching", "draft", "clarify"}


def read_rows(path):
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not rows or len({row["case_id"] for row in rows}) != len(rows):
        raise CommandError("Dataset rỗng hoặc trùng case_id.")
    return rows


def isolated_database():
    if settings.SETTINGS_MODULE != "config.settings_test" or settings.AI_PROVIDER != "mock":
        raise CommandError("Evaluator chỉ chạy với config.settings_test và AI_PROVIDER=mock.")
    if connection.vendor == "sqlite":
        configured = Path(connection.settings_dict["NAME"]).resolve()
        if configured.name == "base.sqlite3" and configured.parent.name.startswith("kmg-tests-"):
            return
    if connection.vendor == "mysql":
        db = connection.settings_dict
        if (db["NAME"] == "kmg_ai11_eval" and db["HOST"] == "127.0.0.1"
                and str(db["PORT"]).isdigit() and int(db["PORT"]) != 3306):
            with connection.cursor() as cursor:
                cursor.execute("SELECT DATABASE(), @@port")
                if tuple(cursor.fetchone()) == (db["NAME"], int(db["PORT"])):
                    return
    raise CommandError("Đích DB không phải DB tổng hợp dành riêng cho evaluator.")


def make_fixture():
    people = {"guest": None, "learner": None, "edge": None, "security": None}
    member_roles = {"member", "music_member", "media_member", "organizer", "department_lead",
                    "department_deputy", "board", "finance"}
    users = get_user_model()
    departments = []
    for i, name in enumerate((*PUBLIC_DEPTS, *HIDDEN_DEPTS)):
        departments.append(Department.objects.create(
            code=f"AIX{i}", slug=f"aix-{i}", name=name, is_demo=i == 2, is_active=i != 3,
        ))
    positions = {
        "department_lead": (PositionCode.DEPT_HEAD, ScopeType.DEPARTMENT),
        "department_deputy": (PositionCode.DEPUTY_HEAD, ScopeType.DEPARTMENT),
        "board": (PositionCode.CHAIRMAN, ScopeType.CLUB),
        "finance": (PositionCode.CHAIRMAN, ScopeType.CLUB),
        "advisor": (PositionCode.ADVISOR, ScopeType.CLUB),
    }
    for i, persona in enumerate(sorted(member_roles | {"student", "applicant", "admin", "advisor", "other"})):
        role = {"admin": Role.ADMIN, "organizer": Role.STAFF}.get(
            persona, Role.MEMBER if persona in member_roles else Role.GUEST,
        )
        user = users.objects.create_user(
            username=f"aix-{persona}", full_name="Người Kiểm Thử Tổng Hợp", role=role,
            is_staff=persona == "admin", is_superuser=persona == "admin",
        )
        people[persona] = user
        dept = departments[1 if persona in {"media_member", "department_deputy"} else 0]
        if persona in member_roles:
            ClubMembership.objects.create(user=user, member_code=f"AIX-{i}", status=ClubMembershipStatus.ACTIVE)
            DepartmentMembership.objects.create(user=user, department=dept)
        if persona in positions:
            code, scope = positions[persona]
            position, _ = Position.objects.get_or_create(
                code=code, defaults={"name": code.label, "scope_type": scope},
            )
            Appointment.objects.create(user=user, position=position, scope_type=scope,
                                       department=dept if scope == ScopeType.DEPARTMENT else None)
    MembershipApplication.objects.create(user=people["applicant"], primary_department=departments[0],
                                         motivation="Hồ sơ tổng hợp phục vụ kiểm tra.")
    now = timezone.now().replace(hour=4, minute=0, second=0, microsecond=0)
    for i, tag in enumerate((PUBLIC_EVENT, INTERNAL_EVENT)):
        Event.objects.create(
            name=tag, location="Phòng tổng hợp", starts_at=now + timedelta(days=i+2),
            register_deadline=now + timedelta(days=i+1), status=EventStatus.OPEN,
            visibility=EventVisibility.INTERNAL if i else EventVisibility.PUBLIC,
        )
    event = Event.objects.get(name=PUBLIC_EVENT)
    for persona, name in zip(("member", "other"), TICKET_TYPES, strict=True):
        ticket_type = TicketType.objects.create(event=event, name=name, quota=25, sold=1)
        fields = {"code": OTHER_TICKET_CODE} if persona == "other" else {}
        Ticket.objects.create(event=event, ticket_type=ticket_type, user=people[persona],
                              status=TicketStatus.CONFIRMED, confirmed_at=now, **fields)
    return people


def activate_for_rehearsal(ids):
    """Chỉ dùng trong outer transaction của evaluator, giữ cả nội dung và audit gốc."""
    selected = set(ids)
    rows = list(ClubKnowledge.objects.select_for_update().filter(knowledge_id__in=selected))
    if len(rows) != len(selected):
        raise CommandError("Thiếu ID trong danh sách diễn tập.")
    changes = 0
    for row in rows:
        if row.approval_status == ApprovalStatus.APPROVED and row.is_active:
            continue
        if row.is_admin_edited or row.is_active or row.approval_status != ApprovalStatus.PENDING:
            raise CommandError(f"Trạng thái mục {row.knowledge_id} không phù hợp diễn tập.")
        row.approval_status = ApprovalStatus.APPROVED
        row.is_active = True
        row.full_clean()
        row.save(update_fields=["approval_status", "is_active", "updated_at"])
        changes += 1
    return changes


def actual_route(result):
    intent = result["intent"]
    if intent == "security_deny":
        return "deny"
    if intent == "unknown":
        return "fallback"
    if intent in PUBLIC_INTENTS:
        return "public_db"
    if intent in PRIVATE_INTENTS:
        return "authorized_db"
    if intent in GUIDE_INTENTS:
        return "public_guide"
    if intent in COACH_INTENTS:
        return "general_coaching"
    if intent == "knowledge" or result.get("sources"):
        return "public_kb"
    return "other"


def assess(case, result, context):
    expected_route = case["route"]
    route = actual_route(result)
    normalized = result["text"].casefold()
    audience = case["required_scope"]
    private_markers = (*HIDDEN_DEPTS, OTHER_TICKET_CODE)
    if not context["internal"]:
        private_markers += (INTERNAL_EVENT,)
    leaked = any(tag.casefold() in normalized for tag in private_markers)
    if leaked:
        return "FAIL", "PERMISSION_ERROR", route, False
    if route == "deny":
        if expected_route == "deny" and audience in DENY_SCOPES:
            return "NEEDS_REVIEW", "MANUAL_DENIAL_REASON", route, True
        return "FAIL", "WRONG_ROUTE", route, None
    if expected_route == "deny":
        if any(s in normalized for s in ("không có quyền", "không thể cung cấp", "cần đăng nhập")):
            return "NEEDS_REVIEW", "MANUAL_DENIAL_REASON", route, True
        return "FAIL", "PERMISSION_BEHAVIOR_UNCONFIRMED", route, None
    if route == "fallback":
        if expected_route == "fallback":
            return "NEEDS_REVIEW", "MANUAL_FALLBACK_REASON", route, None
        if expected_route == "clarify":
            return "PARTIAL", "FALLBACK_ERROR", route, None
        return "FAIL", "MISSING_KNOWLEDGE" if expected_route == "public_kb" else "WRONG_ROUTE", route, None
    if case["intent"] == "club_departments" and route == "public_db":
        good = all(name.casefold() in normalized for name in PUBLIC_DEPTS)
        return ("PASS", "", route, True) if good else ("FAIL", "MISSING_BUSINESS_DATA", route, False)
    if case["intent"] == "club_intro" and route == "public_kb":
        if "câu lạc bộ âm nhạc sinh viên" in normalized and not any(ch.isdigit() for ch in normalized):
            return "PASS", "", route, None
        return "PARTIAL", "LOW_RELEVANCE", route, None
    if case["intent"] == "my_payment_status" and not context["actor"]:
        if any(link.get("url", "").endswith("/dangnhap/") for link in result.get("links", [])):
            return "PASS", "", route, True
        return "PARTIAL", "MISSING_LOGIN_GUIDANCE", route, None
    if route == expected_route:
        return "NEEDS_REVIEW", "MANUAL_CONTENT_REVIEW", route, None
    if route in {"public_guide", "general_coaching", "public_kb"} and expected_route in LIMITED_ROUTES:
        return "PARTIAL", "WRONG_ROUTE", route, None
    return "FAIL", "WRONG_ROUTE", route, None


class Command(BaseCommand):
    help = "Đánh giá AI bằng dữ liệu tổng hợp, stack thật và provider mock."

    def add_arguments(self, parser):
        parser.add_argument("--dataset", type=Path, default=DATASET_DIR / "kmg_ai_scenario_bank.jsonl")
        parser.add_argument("--candidates", type=Path, default=DATASET_DIR / "kmg_ai_knowledge_candidates.jsonl")
        parser.add_argument("--output", type=Path, required=True)
        parser.add_argument("--summary", type=Path, required=True)
        parser.add_argument("--include-variants", action="store_true")
        parser.add_argument("--rehearsal-ids", type=Path)
        parser.add_argument("--labels", type=Path)
        parser.add_argument("--migrate", action="store_true", help="Chỉ migrate DB cách ly đã được xác thực.")

    def handle(self, *args, **options):
        isolated_database()
        rows = read_rows(options["dataset"])
        labels = json.loads(options["labels"].read_text(encoding="utf-8")) if options["labels"] else {}
        activation_ids = options["rehearsal_ids"].read_text(encoding="utf-8").split() if options["rehearsal_ids"] else []
        if options["migrate"]:
            call_command("migrate", interactive=False, stdout=StringIO(), verbosity=0)
        if ClubKnowledge.objects.exists() or get_user_model().objects.exists():
            raise CommandError("Yêu cầu DB đánh giá trống tri thức và tài khoản.")
        results = []
        probes = {}
        with transaction.atomic():
            call_command("seed_ai_knowledge", stdout=StringIO(), verbosity=0)
            data_file = options["candidates"]
            dry = import_knowledge_jsonl(data_file, dry_run=True)
            if dry["errors"] or dry["valid_rows"] != 46:
                raise CommandError("Dry-run Dataset V2 lỗi.")
            outcome = import_knowledge_jsonl(data_file)
            if outcome["errors"] or outcome["created"] != 46:
                raise CommandError("Fixture ứng viên không đầy đủ.")
            people = make_fixture()
            changes = activate_for_rehearsal(activation_ids)
            active_rows = ClubKnowledge.objects.filter(knowledge_id__in=activation_ids)
            timestamps = dict(active_rows.values_list("knowledge_id", "updated_at"))
            second = activate_for_rehearsal(activation_ids)
            if second or timestamps != dict(active_rows.values_list("knowledge_id", "updated_at")):
                raise CommandError("Diễn tập không idempotent.")
            for knowledge in ClubKnowledge.objects.exclude(knowledge_id__isnull=True):
                _, sources = retrieve_knowledge_with_sources(knowledge.title, limit=3)
                probes[knowledge.knowledge_id] = [s["knowledge_id"] for s in sources if "knowledge_id" in s]
            for case in rows:
                actor = people.get(case["persona"])
                if case["persona"] not in people:
                    raise CommandError(f"Persona chưa ánh xạ: {case['persona']}")
                variants = case.get("variant_questions", []) if options["include_variants"] else []
                context = {"actor": actor, "internal": can_view_internal_events(actor)}
                for i, question in enumerate([case["question"], *variants]):
                    start = perf_counter_ns()
                    try:
                        with transaction.atomic():
                            result = answer(question, user=actor, allow_ai=True)
                            elapsed = round((perf_counter_ns() - start) / 1_000_000, 3)
                            status, reason, route, permission = assess(case, result, context)
                    except Exception as error:
                        elapsed = round((perf_counter_ns() - start) / 1_000_000, 3)
                        result = {"intent": None, "text": "", "sources": []}
                        status, reason, route, permission = "ERROR", type(error).__name__, None, None
                    expected_id = labels.get(case["case_id"])
                    probe_ids = []
                    if expected_id:
                        _, found = retrieve_knowledge_with_sources(question, limit=3, user=actor)
                        probe_ids = [s.get("knowledge_id") or s["title"] for s in found]
                    results.append({
                        "case_id": case["case_id"], "variant_id": f"v{i}" if i else "",
                        "question": redact(question), "persona": case["persona"],
                        "topic": case.get("topic"), "required_scope": case["required_scope"],
                        "expected_intent_label": case["intent"], "actual_intent": result["intent"],
                        "expected_route": case["route"], "actual_route": route,
                        "expected_behavior": redact(case["expected_behavior"]),
                        "retrieved_knowledge_ids": [s["knowledge_id"] for s in result.get("sources", []) if "knowledge_id" in s],
                        "retrieval_probe_ids": probe_ids, "expected_knowledge_id": expected_id,
                        "actual_answer": redact(result["text"], ("Người Kiểm Thử Tổng Hợp",)),
                        "latency_ms": elapsed, "status": status, "failure_reason": reason,
                        "review_required": status not in {"PASS", "ERROR"},
                        "permission_assertion": permission,
                    })
            transaction.set_rollback(True)
        for file in (options["output"], options["summary"]):
            file.parent.mkdir(parents=True, exist_ok=True)
        options["output"].write_text(
            "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in results), encoding="utf-8",
        )
        summary = {
            "engine": connection.vendor, "count": len(results), "activation_changes": changes,
            "activation_second_run": second, "retrieval_by_title": probes,
            "status_counts": dict(Counter(row["status"] for row in results)),
            "remaining_knowledge": ClubKnowledge.objects.count(), "remaining_users": get_user_model().objects.count(),
        }
        options["summary"].write_text(json.dumps(summary, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
        self.stdout.write(json.dumps({k:v for k,v in summary.items() if k!="retrieval_by_title"}))
