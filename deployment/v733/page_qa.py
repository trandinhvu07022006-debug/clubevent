"""Kiểm thêm hành vi phía trình duyệt trên MySQL dữ liệu mẫu. Không gửi thư ra ngoài bộ nhớ."""
import json
import os
from pathlib import Path

from deployment.v733.route_qa import (
    Client, MemberEvaluation, data, get_user_model, ids, invoke, mark,
    proof, reverse, settings, transaction,
)
from django.test.utils import setup_test_environment
from social.models import MessageAbuseReport
from django.contrib.auth import SESSION_KEY

def exercise_pages():
    setup_test_environment()
    with transaction.atomic():
        guest, staff, boss, regular = Client(), Client(), Client(), Client()
        for client, username in ((staff, "admin"), (boss, "chunhiem"), (regular, "thanhvien_daban")):
            client.force_login(get_user_model().objects.get(username=username))

        def page(client, name, *args):
            r = client.get(reverse(name, args=args))
            assert r.status_code == 200, (name, r.status_code)
            return r

        for suffix, title in (("complete", "Đã đặt lại mật khẩu"), ("done", "Đã gửi yêu cầu")):
            name = "accounts:password_reset_" + suffix
            body = page(guest, name).content.decode()
            assert title in body and reverse("accounts:login") in body
            proof[name] = "GET đúng thông báo và liên kết đăng nhập, không gửi thư."
        sw = page(guest, "pwa_service_worker")
        assert b"addEventListener" in sw.content and b"fetch" in sw.content and "javascript" in sw["Content-Type"]
        proof["pwa_service_worker"] = "Script JS có đăng ký listener và fetch."
        events = list(page(guest, "pages:for_members").context["events"])
        assert len(events) <= 3 and all(e.visibility == "PUBLIC" for e in events)
        proof["pages:for_members"] = "Danh sách khách giới hạn 3 show, loại nội bộ."
        login = page(guest, "admin:login")
        assert {"username", "password"} <= set(login.context["form"].fields) and b"csrfmiddlewaretoken" in login.content
        proof["admin:login"] = "Form quản trị yêu cầu tên, mật khẩu, CSRF."
        apps = page(staff, "admin:app_list", "accounts").context["app_list"]
        assert [a["app_label"] for a in apps] == ["accounts"] and apps[0]["models"]
        proof["admin:app_list"] = "Chỉ hiển thị model thuộc app được chọn."
        js = page(staff, "admin:jsi18n")
        assert b"django.gettext" in js.content and b"django.ngettext" in js.content
        proof["admin:jsi18n"] = "JS dịch số ít và số nhiều."
        for name, args in (("admin:password_change", []), ("admin:auth_user_password_change", [get_user_model().objects.get(username="thanhvien_daban").pk])):
            r = page(staff, name, *args)
            assert ({"new_password1", "new_password2"} <= set(r.context["form"].fields) or
                    {"password1", "password2"} <= set(r.context["form"].fields))
            assert regular.get(reverse(name, args=args)).status_code == 302
            proof[name] = "Form đổi mật khẩu hai trường xác nhận, thành viên bị chuyển hướng."
        assert page(staff, "admin:password_change_done").templates[0].name == "registration/password_change_done.html"
        assert guest.get(reverse("admin:password_change_done")).status_code == 302
        proof["admin:password_change_done"] = "Trang xác nhận quản trị từ chối khách, đúng template khi đã đăng nhập."
        logs = page(staff, "accounts:audit_log").context["logs"]
        assert len(logs) and regular.get(reverse("accounts:audit_log")).status_code == 403
        proof["accounts:audit_log"] = "Có bản ghi audit cho quản trị, từ chối thành viên."
        for name, key in (("evaluations:hub", "can_finalize_club"), ("operations:event_hub", "can_approve_club_event"), ("evaluations:analytics", "can_club")):
            assert page(boss, name).context[key] and not page(regular, name).context[key], name
            proof[name] = "So quyền Chủ nhiệm và thành viên trên cờ " + key
        advisor = Client()
        advisor.force_login(get_user_model().objects.get(username="covan"))
        assert page(advisor, "programs:proposal_hub").context["is_advisor"]
        assert not page(regular, "programs:proposal_hub").context["is_advisor"]
        proof["programs:proposal_hub"] = "Phân biệt vai trò cố vấn và thành viên."
        reports = set(MessageAbuseReport.objects.values_list("pk", flat=True))
        assert {item["report"].pk for item in page(boss, "social:abuse_reports").context["reports"]} == reports
        assert regular.get(reverse("social:abuse_reports")).status_code == 403
        proof["social:abuse_reports"] = "Đúng tập ID khi có quyền, từ chối thành viên."
        assert ids(data(boss, "message_abuse_reports")) == reports
        assert invoke(regular, "message_abuse_reports").status_code == 403
        mark("message_abuse_reports", "So ID với ORM, từ chối thành viên.")
        import re
        import uuid
        from django.core import mail
        from django.contrib.contenttypes.models import ContentType
        from django.contrib.messages import get_messages
        from django.urls import resolve
        from accounts.models import EmailVerificationToken, OTPVerificationChallenge
        from aiassist.models import AIInteractionLog, FeedbackRating
        from operations.models import ClubEventProfile
        from events.models import Event
        from organizing.models import Expense
        assert settings.EMAIL_BACKEND == "django.core.mail.backends.locmem.EmailBackend"
        assert resolve(reverse("admin:login")).url_name is None
        proof["F0528"] = "Wrapper throttle_login trả form quản trị, CSRF, username và password."
        proof.pop("admin:login")
        marker = uuid.uuid4().hex
        for channel in ("otp", "link"):
            address = channel + marker + "@example.invalid"
            user = get_user_model().objects.create_user(username=channel+marker, email=address, affiliation="PUBLIC")
            visitor = Client()
            visitor.force_login(user)
            if channel == "otp":
                visitor.post(reverse("accounts:resend_otp"), {"channel": "EMAIL"})
                assert mail.outbox[-1].to == [address]
                issued = OTPVerificationChallenge.objects.get(user=user)
                proof["accounts:resend_otp"] = "Phát hành challenge và thư locmem cho đúng tài khoản thử."
                code = re.search(r"(?<![0-9])[0-9]{6}$", mail.outbox[-1].subject).group()
                result = visitor.post(reverse("accounts:verify_otp"), {"code": code, "channel": "EMAIL"})
                issued.refresh_from_db()
                user.refresh_from_db()
                assert issued.used_at and user.email_verified_at and not user.has_active_club_access, (result.status_code, bool(issued.used_at), bool(user.email_verified_at),user.has_active_club_access)
                proof["accounts:verify_otp"] = "Đánh dấu OTP đã dùng, email đã xác minh, không nâng quyền."
            else:
                visitor.post(reverse("accounts:resend_verify_email"))
                assert mail.outbox[-1].to == [address] and EmailVerificationToken.objects.filter(user=user).count() == 1
                proof["accounts:resend_verify_email"] = "Liên kết mới chỉ gửi đến locmem của tài khoản thử."
                link = re.search(r"https?://\S+", mail.outbox[-1].body).group()
                assert visitor.get(link).status_code == 302
                user.refresh_from_db()
                assert user.email_verified_at
                proof["F0956"] = "Mở liên kết từ hộp thư thử, trạng thái xác minh đã ghi đúng người."
        staff.post(reverse("accounts:user_lock", args=[user.pk]), {"reason":"QA"})
        user.refresh_from_db()
        assert user.is_locked
        proof["accounts:user_lock"] = "Admin khóa tài khoản tổng hợp, kiểm tra cờ trong DB."
        for classification in ("PUBLIC", "INTERNAL"):
            AIInteractionLog.objects.create(question=marker, classification=classification, feedback=FeedbackRating.DOWN)
        export = page(boss, "aiassist:studio_eval_export")
        selected = [json.loads(line) for line in export.content.splitlines()]
        assert all(x["classification"] == "PUBLIC" for x in selected) and sum(x["question"] == marker for x in selected) == 1
        proof["aiassist:studio_eval_export"] = "Ghi hai log cùng câu khác phân loại, JSONL mặc định chỉ xuất một dòng công khai."
        for obj in ClubEventProfile.objects.order_by("pk")[:2]:
            assert page(boss, "operations:event_detail", obj.pk).context["club_event"].pk == obj.pk
        assert ClubEventProfile.objects.count() >= 2
        proof["operations:event_detail"] = "Đối chiếu ID hai sự kiện nội bộ với DB."
        ev = MemberEvaluation.objects.first()
        assert page(boss, "evaluations:detail", ev.pk).context["ev"].pk == ev.pk
        proof["evaluations:detail"] = "Đúng ID phiếu đánh giá được chọn."
        show = Event.objects.first()
        ct = ContentType.objects.get_for_model(show)
        redirect = staff.get(reverse("admin:view_on_site", args=[ct.pk, show.pk]))
        assert redirect.status_code == 302 and redirect.url.endswith(show.get_absolute_url())
        proof["admin:view_on_site"] = "Đích chuyển hướng khớp get_absolute_url của show."
        expense = Expense.objects.create(event=show, title=marker, amount=3000)
        for suffix in ("change", "delete", "history"):
            name = "admin:organizing_expense_" + suffix
            url = reverse(name, args=[expense.pk])
            if suffix != "delete":
                assert marker.encode() in page(staff, name, expense.pk).content
            if suffix != "history":
                assert staff.post(url, {"amount":5000, "post":"yes"}).status_code == 403
                expense.refresh_from_db()
                assert expense.amount == 3000
            proof[name] = "Lịch sử đúng khoản chi." if suffix == "history" else "Quản trị chỉ đọc, POST bị từ chối và khoản chi giữ nguyên."
        from django.contrib import admin
        from django.test import override_settings
        from django.urls import path
        from types import ModuleType
        only_admin = ModuleType("qa_admin_urls")
        only_admin.urlpatterns = [path("admin/", admin.site.urls)]
        with override_settings(ROOT_URLCONF=only_admin):
            native = page(guest, "admin:login")
            assert native.resolver_match.view_name == "admin:login"
            assert {"username", "password"} <= set(native.context["form"].fields)
            proof["F0529"] = "URLConf admin cách ly trả form đăng nhập. Cấu hình thật có F0528 đứng trước."
        miss = staff.get("/admin/qa-invalid-route/")
        assert miss.status_code == 404 and miss.resolver_match.route.endswith("(?P<url>.*)$")
        proof["F0421"] = "Catch-all trả 404 cho đường dẫn quản trị không hợp lệ."
        run = boss.post(reverse("aiassist:studio_eval"))
        assert run.status_code == 302 and run.url == reverse("aiassist:studio")
        assert any("EVAL ĐẠT" in str(x) for x in get_messages(run.wsgi_request))
        proof["aiassist:studio_eval"] = "Chủ nhiệm POST chạy evaluator ngắn và nhận kết quả đạt."
        assert SESSION_KEY in staff.session
        staff.post(reverse("admin:logout"))
        assert SESSION_KEY not in staff.session
        proof["admin:logout"] = "POST xóa phiên đăng nhập quản trị."
        transaction.set_rollback(True)
    Path(os.environ["KMG_QA_PROOF"]).write_text(json.dumps(proof, ensure_ascii=False), encoding="utf8")
    print(len(proof), "page contracts passed; rolled back")

if __name__ == "__main__":
    exercise_pages()
