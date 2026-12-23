from deployment.v733.route_qa import *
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
        assert SESSION_KEY in staff.session
        staff.post(reverse("admin:logout"))
        assert SESSION_KEY not in staff.session
        proof["admin:logout"] = "POST xóa phiên đăng nhập quản trị."
        transaction.set_rollback(True)
    Path(os.environ["KMG_QA_PROOF"]).write_text(json.dumps(proof, ensure_ascii=False), encoding="utf8")
    print(len(proof), "page contracts passed; rolled back")

if __name__ == "__main__":
    exercise_pages()
