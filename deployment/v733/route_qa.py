"""Gọi lại các API theo phạm vi trên MySQL dữ liệu mẫu, trong một giao dịch rồi hoàn tác."""

import csv
import io
import json
import logging
import os
from pathlib import Path

import django

django.setup()
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.test import Client
from django.urls import reverse
from deployment.v732.check_runtime import verify
from evaluations.models import MemberEvaluation, EvaluationStatus
from finance.models import FinancialTransaction
from notifications.models import NotificationPreference
from operations.models import Appeal, ClubTask
from organization.models import Department
from social.models import (
    ConversationMember,
    MusicPlaylist,
    SocialComment,
    SocialPost,
    SocialReaction,
    SocialReport,
)
from social.services import create_custom_conversation

verify()
if os.environ.get("KMG_V732_PROFILE") != "qa" or not __debug__:
    raise RuntimeError("Run with assertions enabled on synthetic QA only")
logging.getLogger("django.request").setLevel(logging.CRITICAL)
settings.ALLOWED_HOSTS = ["testserver"]
proof = {}


def mark(name, desc):
    proof["api_v1:" + name] = desc


def invoke(cl, name, *args, verb="get", payload=None):
    url = reverse("api_v1:" + name, args=args)
    return (
        getattr(cl, verb)(url, payload or {}, content_type="application/json")
        if verb != "get"
        else cl.get(url, payload or {})
    )


def signup_secret():
    # Chuỗi hex UUID nằm ở cả email lẫn mật khẩu có thể bị bộ kiểm tra tương đồng của Django từ chối,
    # nên mật khẩu thử dùng bảng chữ cái khác và chỉ tồn tại tạm thời.
    import secrets
    return "".join(secrets.choice("GHIJKLMNOPQRSTUVWXYZghijklmnopqrstuvwxyz!@#%-_") for _ in range(32))


def validation_result(response):
    """Không ghi giá trị biểu mẫu, nội dung yêu cầu hay lỗi kiểm tra thô vào nhật ký."""
    import uuid
    try:
        err = response.json().get("error", {})
    except ValueError:
        err = {}
    allowed = {"username", "password1", "password2", "phone", "email", "otp_channel",
               "school", "full_name", "affiliation", "__all__"}
    code = err.get("code")
    return dict(status=response.status_code, correlation=uuid.uuid4().hex,
                code=code if code in ("VALIDATION_ERROR", "RATE_LIMITED") else "OTHER",
                fields=sorted(allowed.intersection(err.get("details", {}))))


def data(cl, name, *args, verb="get", payload=None):
    r = invoke(cl, name, *args, verb=verb, payload=payload)
    if name == "auth_register" and r.status_code not in (200, 201):
        raise AssertionError(validation_result(r))
    assert r.status_code in (200, 201), (name, r.status_code)
    assert r.json()["ok"]
    return r.json()["data"]


def ids(rows):
    return {r["id"] for r in rows}


def exercise():
    with transaction.atomic():
        member, peer, chief = [
            get_user_model().objects.get(username=n)
            for n in ("thanhvien_daban", "truongban_cm", "chunhiem")
        ]
        cl, other, boss = Client(), Client(), Client()
        for c, u in ((cl, member), (other, peer), (boss, chief)):
            c.force_login(u)
        for uname in (
            "thanhvien_daban",
            "truongban_cm",
            "phocn_nhansu",
            "chunhiem",
            "covan",
            "admin",
            "ungvien_guest",
        ):
            u = get_user_model().objects.get(username=uname)
            co = Client()
            co.force_login(u)
            for name, q in [
                ("appeals", Appeal.objects.filter(appellant=u)[:50]),
                (
                    "tasks",
                    ClubTask.objects.filter(
                        assignees__user=u, assignees__is_active=True
                    ).distinct()[:100],
                ),
                (
                    "evaluations_my",
                    MemberEvaluation.objects.filter(
                        member=u, status=EvaluationStatus.CONFIRMED
                    ),
                ),
            ]:
                got = data(co, name)
                assert ids(got) == {obj.pk for obj in q}
                assert invoke(Client(), name).status_code == 401
                mark(
                    name,
                    "GET so toàn bộ ID đúng chủ sở hữu/phạm vi, 7 tài khoản và khách.",
                )
        for name, field, q in [
            ("auth_sessions", "sessions", member.device_sessions.all()[:20]),
            ("my_skills", "skills", member.user_skills.all()),
        ]:
            got = data(cl, name)[field]
            assert ids(got) == {obj.pk for obj in q}
            mark(name, "GET so ID với ORM của chủ tài khoản.")
        pref = data(cl, "notification_preferences")
        new = not pref["email_event_rsvp"]
        assert (
            data(
                cl,
                "notification_preferences",
                verb="post",
                payload={"email_event_rsvp": new},
            )["email_event_rsvp"]
            == new
        )
        assert NotificationPreference.objects.get(user=member).email_event_rsvp == new
        mark(
            "notification_preferences",
            "POST đảo tùy chọn RSVP của thành viên, đọc lại DB.",
        )
        value = data(
            cl,
            "music_playlists",
            verb="post",
            payload={"title": "QA V733", "visibility": "PRIVATE"},
        )
        playlist = MusicPlaylist.objects.get(pk=value["id"], owner=member)
        assert playlist.pk in ids(data(cl, "music_playlists")["mine"])
        assert invoke(other, "music_playlist_detail", playlist.pk).status_code == 403
        assert (
            data(
                cl,
                "music_playlist_detail",
                playlist.pk,
                verb="patch",
                payload={"title": "QA updated"},
            )["title"]
            == "QA updated"
        )
        playlist.refresh_from_db()
        assert playlist.title == "QA updated"
        mark(
            "music_playlists",
            "POST tạo playlist riêng đúng owner, truy vấn danh sách xác nhận ID.",
        )
        mark(
            "music_playlist_detail",
            "PATCH tiêu đề, đọc lại DB, thành viên khác bị từ chối.",
        )
        room = create_custom_conversation(member, title="QA V733", member_users=[peer])
        assert room.pk in ids(data(other, "conversations"))
        assert (
            data(other, "conversation_leave", room.pk, verb="post")["conversation_id"]
            == room.pk
        )
        assert room.pk not in ids(data(other, "conversations"))
        assert ConversationMember.objects.get(conversation=room, user=peer).left_at
        mark("conversations", "Phòng có trước khi rời và biến mất sau khi rời.")
        mark(
            "conversation_leave",
            "POST đặt left_at trên đúng thành viên, danh sách cập nhật.",
        )
        post = data(
            cl,
            "social_posts",
            verb="post",
            payload={"content": "QA V733 post", "visibility": "CLUB"},
        )
        row = SocialPost.objects.get(pk=post["id"], author=member)
        assert row.pk in ids(data(cl, "social_posts"))
        mark("social_posts", "POST tạo bài CLB với đúng tác giả, GET trả đúng ID.")
        comment = data(
            other,
            "social_post_comments",
            row.pk,
            verb="post",
            payload={"content": "QA comment"},
        )
        assert SocialComment.objects.filter(
            pk=comment["id"], post=row, author=peer
        ).exists()
        mark("social_post_comments", "POST ghi bình luận đúng bài và tác giả.")
        for n in (1, 0):
            data(
                other,
                "social_post_react",
                row.pk,
                verb="post",
                payload={"reaction_type": "LIKE"},
            )
            assert SocialReaction.objects.filter(post=row, user=peer).count() == n
        mark("social_post_react", "Thả rồi bỏ cảm xúc, số dòng từ 1 về 0.")
        report = data(
            other,
            "social_post_report",
            row.pk,
            verb="post",
            payload={"reason": "QA verifies flag"},
        )
        assert SocialReport.objects.filter(
            pk=report["id"], post=row, reporter=peer
        ).exists()
        mark("social_post_report", "POST tạo báo cáo ở đúng bài, đúng người gửi.")
        rows = data(boss, "finance_transactions")
        assert ids(rows) == {x.pk for x in FinancialTransaction.objects.all()[:200]}
        assert invoke(cl, "finance_transactions").status_code == 403
        mark(
            "finance_transactions",
            "Danh sách ledger khớp PK, thành viên thường không có quyền.",
        )
        dep = Department.objects.filter(is_active=True).first()
        detail = data(boss, "analytics_summary", payload={"department_id": dep.pk})
        assert detail["department"] == {"id": dep.pk, "name": dep.name}
        mark("analytics_summary", "Đúng PK và tên Ban khi lọc theo Ban.")
        for name in ("analytics_export_csv", "finance_ledger_export"):
            r = invoke(boss, name)
            assert (
                r.status_code == 200
                and "attachment" in r["Content-Disposition"]
                and "no-store" in r["Cache-Control"]
            )
            content = list(csv.reader(io.StringIO(r.content.decode("utf-8-sig"))))
            if name == "analytics_export_csv":
                totals = data(boss, "analytics_summary")["club_kpis"]
                assert [
                    "Thành viên chính thức (ACTIVE)",
                    str(totals["active_members"]),
                ] in content
            else:
                assert (
                    content[0][0] == "Mã phiếu"
                    and len(content) == FinancialTransaction.objects.count() + 1
                )
            assert invoke(cl, name).status_code == 403
            mark(
                name,
                "CSV có hàng dữ liệu, đúng định dạng, cấm cache và từ chối vai trò không có quyền.",
            )
        from notifications.models import PushSubscription
        from operations.models import DisciplineCase, ClubEventProfile
        from organization.models import DepartmentMembership, DeptMembershipStatus
        from social.models import SocialModerationLog
        from events.models import Event
        from django.utils.html import escape

        queue = data(boss, "social_moderation_queue")
        assert any(it["post_id"] == row.pk and it["id"] == report["id"] for it in queue)
        mark(
            "social_moderation_queue",
            "Hàng chờ của chủ nhiệm chứa đúng báo cáo vừa tạo.",
        )
        action = data(
            boss,
            "social_post_moderate",
            row.pk,
            verb="post",
            payload={
                "action": "HIDE",
                "note": "QA moderation",
                "report_id": report["id"],
            },
        )
        assert SocialModerationLog.objects.filter(
            pk=action["log_id"], post=row, action="HIDE"
        ).exists()
        assert row.pk not in ids(data(other, "social_posts"))
        mark(
            "social_post_moderate",
            "Ẩn bài, kiểm ledger theo PK và bài biến mất khỏi feed của người báo cáo.",
        )
        departments = list(Department.objects.filter(is_active=True))
        for dept in departments:
            detail = data(boss, "department_detail", dept.slug)
            assert detail["slug"] == dept.slug and detail["name"] == dept.name
            roster = data(boss, "department_members", dept.slug)
            assert {r["user_id"] for r in roster["members"]} == set(
                DepartmentMembership.objects.filter(
                    department=dept, status=DeptMembershipStatus.ACTIVE
                ).values_list("user_id", flat=True)
            )
        assert departments
        mark("department_detail", "So slug, tên của từng Ban active với DB.")
        mark(
            "department_members",
            "Đối chiếu toàn bộ ID thành viên theo đúng Ban đang hoạt động.",
        )
        for person, client in [(chief, boss), (member, cl)]:
            result = data(client, "discipline_cases")
            qs = (
                DisciplineCase.objects.all()[:100]
                if person == chief
                else DisciplineCase.objects.filter(target_user=person)
            )
            assert ids(result) == {obj.pk for obj in qs}
        mark(
            "discipline_cases",
            "So tập hồ sơ của chính thành viên và danh sách cho Chủ nhiệm.",
        )
        event_rows = data(boss, "club_events")
        assert ids(event_rows) == {r.pk for r in ClubEventProfile.objects.all()[:100]}
        mark("club_events", "GET đúng toàn bộ PK hồ sơ sự kiện cho chủ nhiệm.")
        subscription = {
            "endpoint": "https://example.invalid/qa-subscription",
            "keys": {"p256dh": "qa-fixture", "auth": "qa-fixture"},
        }
        sub = data(cl, "push_subscribe", verb="post", payload=subscription)
        again = data(cl, "push_subscribe", verb="post", payload=subscription)
        assert sub["created"] and not again["created"] and sub["id"] == again["id"]
        assert PushSubscription.objects.filter(
            pk=sub["id"], user=member, is_active=True
        ).exists()
        mark(
            "push_subscribe",
            "Hai POST tạo một subscription tổng hợp, chủ sở hữu và trạng thái đúng.",
        )
        public = (
            Event.objects.filter(visibility="PUBLIC").exclude(status="DRAFT").first()
        )
        export = Client().get(reverse("events:ics", args=[public.pk]))
        assert export.status_code == 200 and "text/calendar" in export["Content-Type"]
        assert (
            "BEGIN:VEVENT" in export.content.decode()
            and public.name in export.content.decode()
        )
        proof["events:ics"] = "Lịch iCalendar có VEVENT và đúng tên show công khai."
        import uuid
        from accounts.models import UserSession
        from notifications.models import Notification
        from programs.models import DepartmentProposal, PracticeParticipant
        from programs.services import can_view_proposal
        from events.models import TicketType
        from django.utils import timezone
        from django.test.utils import setup_test_environment

        setup_test_environment()
        marker = uuid.uuid4().hex
        actor = get_user_model().objects.create_user(username="qa_" + marker)
        actor_client = Client()
        actor_client.force_login(actor)
        sessions = [
            UserSession.objects.create(
                user=actor, session_key=uuid.uuid4().hex, device_label="QA-" + str(i)
            )
            for i in range(4)
        ]
        foreign = UserSession.objects.create(
            user=peer, session_key=uuid.uuid4().hex, device_label="other-" + marker
        )
        screen = actor_client.get(reverse("accounts:sessions"))
        assert (
            sessions[0] in screen.context["sessions"]
            and foreign not in screen.context["sessions"]
        )
        assert (
            b"QA-0" in screen.content
            and foreign.device_label.encode() not in screen.content
        )
        proof["accounts:sessions"] = (
            "GET xác nhận đúng phiên thiết bị của chủ sở hữu và ẩn phiên người khác."
        )
        assert (
            invoke(
                actor_client, "auth_session_revoke", foreign.pk, verb="post"
            ).status_code
            == 404
        )
        assert (
            data(actor_client, "auth_session_revoke", sessions[0].pk, verb="post")[
                "revoked_session_id"
            ]
            == sessions[0].pk
        )
        sessions[0].refresh_from_db()
        assert sessions[0].revoked_at
        mark(
            "auth_session_revoke",
            "Chủ phiên thu hồi, DB đặt revoked_at, phiên tài khoản khác trả 404.",
        )
        assert (
            actor_client.post(
                reverse("accounts:session_revoke", args=[sessions[1].pk])
            ).status_code
            == 302
        )
        sessions[1].refresh_from_db()
        assert sessions[1].revoked_at
        proof["accounts:session_revoke"] = (
            "POST thu hồi phiên trên web, kiểm đúng timestamp trong DB."
        )
        assert (
            actor_client.post(reverse("accounts:session_revoke_others")).status_code
            == 302
        )
        assert not UserSession.objects.filter(
            pk__in=[s.pk for s in sessions], revoked_at=None
        ).exists()
        foreign.refresh_from_db()
        assert not foreign.revoked_at
        proof["accounts:session_revoke_others"] = (
            "Thu hồi hết phiên khác của một tài khoản và giữ nguyên phiên ngoài tài khoản."
        )
        notices = [
            Notification.objects.create(
                user=u, kind="SYSTEM", title=marker, message="QA"
            )
            for u in (member, peer)
        ]
        assert cl.post(reverse("notifications:read_all")).status_code in (200, 302)
        for n in notices:
            n.refresh_from_db()
        assert notices[0].is_read and not notices[1].is_read
        proof["notifications:read_all"] = (
            "POST đánh dấu đúng thông báo, thông báo của thành viên khác vẫn chưa đọc."
        )
        for co, u in [(cl, member), (boss, chief)]:
            visible = data(co, "proposals")
            assert ids(visible) == {
                x.pk
                for x in DepartmentProposal.objects.all()
                if can_view_proposal(u, x)
            }
        mark(
            "proposals",
            "So ID đề xuất theo quyền xem từng đối tượng của thành viên và chủ nhiệm.",
        )
        participant = PracticeParticipant.objects.filter(user=member).first()
        if participant:
            data(
                cl,
                "practice_attendance",
                participant.session_id,
                verb="post",
                payload={"response_status": "CONFIRMED"},
            )
            participant.refresh_from_db()
            assert participant.response_status == "CONFIRMED"
            mark(
                "practice_attendance",
                "POST xác nhận đúng RSVP, kiểm trạng thái hàng tham dự.",
            )
        assert actor_client.post(reverse("accounts:logout")).status_code == 302
        assert "_auth_user_id" not in actor_client.session
        proof["accounts:logout"] = "POST đăng xuất xóa định danh khỏi phiên."
        staff = get_user_model().objects.create_superuser(
            username="operator_" + marker, email="qa@example.invalid", password=None
        )
        staffer = Client()
        staffer.force_login(staff)
        show = Event.objects.create(
            name="QA V733 " + marker,
            location="QA",
            starts_at=timezone.now() + timezone.timedelta(days=6),
            register_deadline=timezone.now() + timezone.timedelta(days=5),
            capacity=15,
            status="DRAFT",
        )
        tier = TicketType.objects.create(
            event=show, name="QA tier", price=100, quota=3, sold=0
        )
        assert (
            staffer.post(reverse("events:tt_delete", args=[tier.pk])).status_code == 302
        )
        assert (
            not TicketType.objects.filter(pk=tier.pk).exists()
            and Event.objects.filter(pk=show.pk).exists()
        )
        proof["events:tt_delete"] = "POST xóa hạng vé chưa bán, giữ nguyên sự kiện."
        assert (
            staffer.post(
                reverse("events:set_status", args=[show.pk]), {"status": "OPEN"}
            ).status_code
            == 302
        )
        show.refresh_from_db()
        assert show.status == "OPEN"
        proof["events:set_status"] = (
            "POST mở bán cho show nháp và đọc lại trạng thái từ MySQL."
        )
        from finance.models import FundCategory, MemberContribution
        from programs.services import filter_accessible_documents
        from tempfile import TemporaryDirectory
        from django.core.files.uploadedfile import SimpleUploadedFile
        from django.test import override_settings
        from PIL import Image

        for co, u in [(cl, member), (other, peer), (boss, chief)]:
            expected = {it["document"].pk for it in filter_accessible_documents(u)}
            assert ids(data(co, "documents")) == expected
        mark(
            "documents",
            "Danh mục vault của 3 vai trò khớp tập tài liệu theo chính sách.",
        )
        pref_page = cl.post(
            reverse("notifications:update_preferences"), {"email_important": "1"}
        )
        assert pref_page.status_code == 302
        pref = NotificationPreference.objects.get(user=member)
        assert (
            pref.email_important
            and not pref.web_push_enabled
            and not pref.email_event_rsvp
        )
        proof["notifications:update_preferences"] = (
            "Web POST cập nhật đủ các kênh đã chọn và bỏ chọn."
        )
        query = peer.public_name
        options = data(cl, "music_recipients_search", payload={"q": query})
        assert any(item["id"] == peer.pk for item in options)
        assert all(
            set(item)
            == {"id", "member_code", "public_name", "avatar_url", "department_names"}
            for item in options
        )
        mark(
            "music_recipients_search",
            "Khớp người nhận bằng tên hiển thị và đúng 5 trường được phép.",
        )
        cat = FundCategory.objects.filter(is_active=True, tx_type="INCOME").first()
        tx = data(
            boss,
            "finance_transactions",
            verb="post",
            payload={
                "category": cat.code,
                "tx_type": "INCOME",
                "title": "QA income",
                "amount": 20000,
            },
        )
        record = FinancialTransaction.objects.get(pk=tx["id"])
        assert record.amount == 20000 and record.status == "PENDING_APPROVAL"
        # Kiểm luồng trạng thái với người lập và người duyệt là hai người khác nhau.
        admin = Client()
        admin.force_login(get_user_model().objects.get(username="admin"))
        data(
            admin,
            "finance_transaction_review",
            record.pk,
            verb="post",
            payload={"decision": "APPROVE"},
        )
        record.refresh_from_db()
        assert (
            record.status == "CONFIRMED"
            and record.approved_by_id != record.created_by_id
        )
        mark(
            "finance_transaction_review",
            "Người duyệt khác người lập, kiểm trạng thái CONFIRMED và người duyệt.",
        )
        adj = data(
            boss,
            "finance_transaction_adjust",
            record.pk,
            verb="post",
            payload={"direction": "DEBIT", "amount": 1000, "reason": "QA correction"},
        )
        adjustment = FinancialTransaction.objects.get(pk=adj["id"])
        assert adjustment.adjusted_from_id == record.pk and adjustment.amount == 1000
        record.refresh_from_db()
        assert record.amount == 20000
        mark(
            "finance_transaction_adjust",
            "Tạo bút toán liên kết phiếu gốc, số tiền phiếu cũ giữ nguyên.",
        )
        contribution = data(
            boss,
            "finance_contributions",
            verb="post",
            payload={
                "member_id": member.pk,
                "title": "QA contribution",
                "period_label": "QA",
                "amount": 2000,
            },
        )
        assert MemberContribution.objects.filter(
            pk=contribution["id"], member=member, amount=2000
        ).exists()
        mark(
            "finance_contributions",
            "POST tạo khoản đóng góp đúng thành viên và số tiền.",
        )
        start = timezone.localtime() + timezone.timedelta(days=30)
        form = {
            "name": "QA UI " + marker,
            "category": "MUSIC",
            "description": "QA",
            "location": "QA",
            "starts_at": start.strftime("%Y-%m-%dT%H:%M"),
            "ends_at": (start + timezone.timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M"),
            "register_deadline": (start - timezone.timedelta(days=1)).strftime(
                "%Y-%m-%dT%H:%M"
            ),
            "budget": "0",
            "capacity": "9",
        }
        with (
            TemporaryDirectory(prefix="kmg-qa-poster-") as temp,
            override_settings(MEDIA_ROOT=temp),
        ):
            img = io.BytesIO()
            Image.new("RGB", (60, 90), "blue").save(img, "PNG")
            poster = SimpleUploadedFile(
                "qa-poster.png", img.getvalue(), content_type="image/png"
            )
            resp = staffer.post(reverse("events:create"), {**form, "cover": poster})
            assert resp.status_code == 302
            created = Event.objects.get(name=form["name"])
            assert created.cover.storage.exists(created.cover.name)
            form["location"] = "QA upper room"
            assert (
                staffer.post(
                    reverse("events:update", args=[created.pk]), form
                ).status_code
                == 302
            )
            created.refresh_from_db()
            assert created.location == form[
                "location"
            ] and created.cover.storage.exists(created.cover.name)
            tier_url = reverse("events:tt_create", args=[created.pk])
            assert (
                staffer.post(
                    tier_url, {"name": "QA ticket", "quota": 10, "price": 5000}
                ).status_code
                == 200
            )
            assert not TicketType.objects.filter(event=created).exists()
            assert (
                staffer.post(
                    tier_url, {"name": "QA ticket", "quota": 9, "price": 5000}
                ).status_code
                == 302
            )
            assert TicketType.objects.filter(
                event=created, quota=9, price=5000
            ).exists()
        for name in ("create", "update", "tt_create"):
            proof["events:" + name] = (
                "HTTP fixture tổng hợp, poster đọc lại được, kiểm địa điểm, giá và quota kể cả trường hợp vượt sức chứa."
            )
        import re
        from django.core import mail
        from accounts.models import OTPVerificationChallenge
        from recruitment.models import Application

        new_client = Client()
        address = marker + "@example.invalid"
        reg = data(
            new_client,
            "auth_register",
            verb="post",
            payload={
                "username": "qa" + marker[:12],
                "full_name": "QA member",
                "affiliation": "PUBLIC",
                "email": address,
                "password1": signup_secret(),
                "otp_channel": "EMAIL",
            },
        )
        created_user = get_user_model().objects.get(pk=reg["user_id"])
        assert (
            not created_user.email_verified_at
            and reg["otp_sent"]
            and mail.outbox[-1].to == [address]
        )
        mark(
            "auth_register",
            "POST tạo khách chờ xác minh, gửi tới hộp thư locmem tổng hợp.",
        )
        first = OTPVerificationChallenge.objects.get(
            user=created_user, invalidated_at=None
        )
        data(new_client, "auth_otp_send", verb="post", payload={"channel": "EMAIL"})
        first.refresh_from_db()
        assert first.invalidated_at and mail.outbox[-1].to == [address]
        mark(
            "auth_otp_send",
            "Gửi lại vào locmem và vô hiệu challenge trước của đúng tài khoản.",
        )
        code = re.search(r"(?<![0-9])[0-9]{6}$", mail.outbox[-1].subject).group()
        data(
            new_client,
            "auth_otp_verify",
            verb="post",
            payload={"channel": "EMAIL", "code": code},
        )
        created_user.refresh_from_db()
        assert (
            created_user.email_verified_at and not created_user.has_active_club_access
        )
        mark(
            "auth_otp_verify",
            "Mã lấy từ hộp thư QA kích hoạt email, quyền nội bộ vẫn bị giới hạn.",
        )
        for co, u in [(cl, member), (other, peer)]:
            tasks = co.get(reverse("operations:task_list"))
            expected_ids = {
                i.pk
                for i in ClubTask.objects.filter(
                    assignees__user=u, assignees__is_active=True
                ).distinct()[:50]
            }
            assert {obj.pk for obj in tasks.context["my_tasks"]} == expected_ids
            for obj in tasks.context["my_tasks"][:1]:
                detail = co.get(reverse("operations:task_detail", args=[obj.pk]))
                assert (
                    detail.context["task"].pk == obj.pk
                    and escape(obj.title).encode() in detail.content
                )
                proof["operations:task_detail"] = (
                    "Mở nhiệm vụ thuộc người nhận, so PK DB và tiêu đề HTML."
                )
            cases = co.get(reverse("operations:discipline_center"))
            assert {r.pk for r in cases.context["my_cases"]} == {
                r.pk for r in DisciplineCase.objects.filter(target_user=u)
            }
            perm = co.get(reverse("recruitment:my_application"))
            assert {r.pk for r in perm.context["apps"]} == {
                r.pk for r in Application.objects.filter(user=u)
            }
            music = co.get(reverse("social:music_hub"))
            assert {r.pk for r in music.context["my_playlists"]} == {
                r.pk for r in MusicPlaylist.objects.filter(owner=u)
            }
        proof["operations:task_list"] = "So ID công việc được phân của hai thành viên."
        proof["operations:discipline_center"] = (
            "So toàn bộ ID hồ sơ của chính thành viên trên web."
        )
        proof["recruitment:my_application"] = (
            "So danh sách đơn trong giao diện với các đơn của chính chủ."
        )
        proof["social:music_hub"] = (
            "Playlist riêng mới tạo xuất hiện đúng cho chủ, không xuất hiện trong mục của người khác."
        )
        analyst = boss.get(reverse("evaluations:analytics_csv"))
        assert (
            analyst.content.decode("utf-8-sig")
            .splitlines()[0]
            .startswith("BÁO CÁO PHÂN TÍCH")
        )
        assert cl.get(reverse("evaluations:analytics_csv")).status_code == 403
        proof["evaluations:analytics_csv"] = (
            "Chủ nhiệm xuất đúng báo cáo CSV, thành viên thường bị từ chối."
        )
        hub = boss.get(reverse("events:dashboard"))
        assert hub.context["total_sold"] == sum(r["sold"] for r in hub.context["rows"])
        assert hub.context["total_revenue"] == sum(
            r["revenue"] for r in hub.context["rows"]
        )
        proof["events:dashboard"] = (
            "Trang thống kê trả tổng bán và doanh thu khớp từng show trong bảng hiển thị."
        )
        feed = cl.get(reverse("social:feed"), {"scope": "PERSONAL"})
        assert all(r["author_id"] == member.pk for r in feed.context["posts"])
        own = data(
            cl,
            "social_posts",
            verb="post",
            payload={"content": "QA personal", "visibility": "PERSONAL"},
        )
        mine = cl.get(reverse("social:feed"), {"scope": "PERSONAL"})
        theirs = other.get(reverse("social:feed"), {"scope": "PERSONAL"})
        assert own["id"] in ids(mine.context["posts"]) and own["id"] not in ids(
            theirs.context["posts"]
        )
        proof["social:feed"] = "Bài cá nhân mới chỉ thấy ở feed cá nhân của tác giả."
        assert (
            cl.get(reverse("social:conversation_detail", args=[room.pk])).status_code
            == 200
        )
        assert (
            other.get(reverse("social:conversation_detail", args=[room.pk])).status_code
            == 403
        )
        proof["social:conversation_detail"] = (
            "Chủ phòng mở được, người vừa rời phòng bị từ chối."
        )
        transaction.set_rollback(True)
    Path(os.environ["KMG_QA_PROOF"]).write_text(
        json.dumps(proof, ensure_ascii=False), encoding="utf8"
    )
    print(len(proof), "contracts passed; rolled back")


if __name__ == "__main__":
    exercise()
