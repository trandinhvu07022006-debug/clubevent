"""V7.3.3 business assertions on isolated Django fixtures, rolled back per test."""
from datetime import timedelta
from pathlib import Path

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from .models import Appointment, PermissionGrant, MembershipApplication, UserSkill
from organizing import tests as organizing_tests
from django.urls import reverse
from django.utils import timezone

from evaluations import test_phase5_evaluations as ev
from operations import test_phase2_operations as op
from programs import test_phase3_programs as pr
from social import test_phase4_social as so


class Contract:
    def api(self, user, name, obj=None, expected=200, **body):
        self.client.force_login(user)
        response = self.client.post(reverse("api_v1:" + name, args=[obj.pk] if obj else []),
                                    body, content_type="application/json")
        self.assertEqual(response.status_code, expected, name)
        self.assertTrue(response.json()["ok"])
        return response.json()["data"]

    def form(self, user, route, args, **body):
        self.client.force_login(user)
        result = self.client.post(reverse(route, args=args), body)
        self.assertEqual(result.status_code, 302)
        return result

    def download(self, user, outsider, name, obj, content):
        url = reverse(name, args=[obj.pk])
        self.client.force_login(outsider)
        self.assertEqual(self.client.get(url).status_code, 403)
        self.client.force_login(user)
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")
        self.assertEqual(b"".join(response.streaming_content), content)


class OperationsContracts(Contract, op.Phase2OperationsBase):
    def test_F0086_review(self):
        t = self._task([self.member_a])
        op.submit_task_deliverable(actor=self.member_a, task=t, submission_note="QA")
        result = self.api(self.head, "task_review", t, 201, decision=op.TaskReviewDecision.APPROVED,
                          quality_score=4, feedback="Hoàn thành đúng kế hoạch")
        self.assertEqual(result["decision"], op.TaskReviewDecision.APPROVED)
        from operations.models import TaskReview
        self.assertEqual(TaskReview.objects.get(pk=result["review_id"], task=t).quality_score, 4)

    def test_F0016_review(self):
        item = op.create_club_event(actor=self.head, lead_department=self.dept_cm, name="QA rehearsal",
                                    location="QA", starts_at=timezone.now()+timedelta(days=5),
                                    event_scope=op.ClubEventScope.CLUB_WIDE)
        op.submit_club_event_for_approval(self.head, item)
        self.api(self.chairman, "club_event_review", item, approved=True)
        item.refresh_from_db()
        self.assertEqual(item.approved_by_id, self.chairman.pk)

    def test_F0022_discipline(self):
        for i in range(4):
            event = self._published_club_event(name=f"QA {i}")
            att = op.EventAttendance.objects.get(club_event=event, user=self.member_a)
            op.record_member_event_checkin(actor=self.chairman, attendance=att, checkin_status=op.CheckinStatus.NO_SHOW)
        case = op.DisciplineCase.objects.get(target_user=self.member_a)
        result = self.api(self.chairman, "discipline_case_resolve", case,
                          status="EXEMPTED_DISMISSED", resolution_note="Đã đối chiếu giấy xin phép")
        case.refresh_from_db()
        self.assertEqual(case.status, "EXEMPTED_DISMISSED")
        self.assertEqual(result["status"], case.status)

    def test_F0006_appeal(self):
        op.suspend_club_member(actor=self.chairman, target_user=self.member_a, reason="QA review")
        data = self.api(self.member_a, "appeals", None, 201,
                        target_type=op.AppealTargetType.MEMBERSHIP_SUSPENSION, reason="Hồ sơ bổ sung")
        appeal = op.Appeal.objects.get(pk=data["id"])
        self.api(self.vc_hr, "appeal_adjudicate", appeal,
                 status=op.AppealStatus.OVERTURNED, decision_note="Đối chiếu bằng chứng")
        appeal.refresh_from_db()
        self.assertEqual(appeal.status, op.AppealStatus.OVERTURNED)


class EvaluationContracts(Contract, TestCase):
    setUp = ev.Phase5EvaluationsTests.setUp
    _make_user = ev.Phase5EvaluationsTests._make_user

    def test_F1029_draft(self):
        result = self.form(self.head_cm, "evaluations:draft_new", [], member_id=self.single_member.pk,
                           dept_id=self.dept_cm.pk)
        item = ev.MemberEvaluation.objects.get(member=self.single_member, department=self.dept_cm)
        self.assertEqual(item.status, "DRAFT")
        self.assertEqual(result.url, reverse("evaluations:detail", args=[item.pk]))

    def test_F0030_F0031_finalize_and_reply(self):
        item = ev.create_or_update_evaluation_draft(self.head_cm, cycle=self.cycle, member=self.single_member,
            department=self.dept_cm, criteria={ev.EvaluationCriterion.TASK_COMPLETION:4}, overall_rating=ev.OverallRating.MEETS)
        self.api(self.head_cm, "evaluations_finalize", item)
        item.refresh_from_db()
        self.assertEqual(item.status, "CONFIRMED")
        data = self.api(self.single_member, "evaluations_response", item, 201, message="Đã xem đánh giá")
        self.assertEqual(data["author_id"], self.single_member.pk)
        self.assertTrue(item.responses.filter(pk=data["id"], author=self.single_member, message="Đã xem đánh giá").exists())

    def test_F0071_recognition(self):
        rec = ev.nominate_recognition(self.head_cm, recipient=self.single_member, title="Đóng góp",
            citation="Có nhiều đóng góp cho chương trình", scope=ev.RecognitionScope.DEPARTMENT,
            department=self.dept_cm, cycle=self.cycle, is_public=True)
        self.api(self.chairman, "recognition_verify", rec, decision="APPROVE", is_public=True)
        rec.refresh_from_db()
        self.assertEqual(rec.status, "VERIFIED")
        self.assertTrue(rec.is_public)


class ProgramContracts(Contract, pr.Phase3Base):
    def test_F0068_F0067_convert(self):
        item = pr.create_proposal(actor=self.chairman, department=self.dept_cm, title="Workshop",
            proposal_type=pr.ProposalType.TRAINING, scope=pr.ProposalScope.DEPARTMENT,
            summary="Đào tạo kỹ thuật", submit_immediately=True)
        data = self.api(self.head_cm, "proposal_review", item, decision=pr.ProposalReviewDecision.APPROVE,
                        feedback="Đồng ý triển khai")
        item.refresh_from_db()
        self.assertEqual(item.status, "APPROVED")
        self.assertEqual(data["decision"], pr.ProposalReviewDecision.APPROVE)
        result = self.api(self.head_cm, "proposal_convert", item, 201, target="course")
        from programs.models import TrainingCourse
        self.assertTrue(TrainingCourse.objects.filter(pk=result["course_id"], department=self.dept_cm).exists())

    def test_F0089_enroll(self):
        from programs.models import TrainingEnrollment
        now = timezone.now()
        course = pr.create_training_course(actor=self.deputy_cm, department=self.dept_cm, title="Workshop",
            location="QA", starts_at=now+timedelta(hours=10), ends_at=now+timedelta(hours=12),
            capacity=1, instructor=self.head_cm)
        result = self.api(self.member_guitar, "training_enroll", course, 201)
        enrolled = TrainingEnrollment.objects.get(pk=result["enrollment_id"], course=course)
        self.assertEqual(enrolled.user_id, self.member_guitar.pk)
        self.assertEqual(enrolled.status, result["status"])

    def test_F1020_showcase(self):
        from programs.models import DepartmentShowcaseItem
        self.form(self.head_cm, "programs:department_add_showcase", [self.dept_cm.slug],
                  title="QA chords", summary="Chord sheet", category_label="QA")
        self.assertTrue(DepartmentShowcaseItem.objects.filter(department=self.dept_cm, title="QA chords").exists())

    def test_F0026_F0027_vault(self):
        item, version = pr.create_confidential_document(actor=self.head_cm, title="QA vault",
            classification=pr.DocumentClassification.HIGHLY_RESTRICTED,
            uploaded_file=SimpleUploadedFile("fixture.txt", b"synthetic", content_type="text/plain"),
            department=self.dept_cm)
        self.download(self.head_cm, self.member_tt, "api_v1:document_download", item, b"synthetic")
        result = self.api(self.chairman, "document_break_glass", item, 201,
                          reason="Đối soát khẩn cấp hồ sơ kiểm tra quyền tài liệu", duration_hours=1)
        self.assertTrue(result["is_break_glass"])
        self.assertTrue(pr.DocumentAccessLog.objects.filter(document=item, actor=self.chairman,
                        action=pr.DocumentAccessAction.BREAK_GLASS).exists())


class AttachmentContracts(Contract, so.Phase4SocialBase):
    def test_F0075_download(self):
        post = so.create_social_post(self.head_cm, content="QA", visibility=so.SocialPostVisibility.DEPARTMENT,
            department=self.dept_cm, attachments=[SimpleUploadedFile("qa.png", so._make_clean_png_bytes(), content_type="image/png")])
        file = so.SocialPostAttachment.objects.get(post=post)
        self.download(self.member_cm, self.member_tt, "api_v1:social_attachment_download", file, Path(file.file.path).read_bytes())

    def test_F0048_chat_download(self):
        room = so.get_or_create_direct_conversation(self.member_cm, self.member_tt)
        image = SimpleUploadedFile("qa.png", so._make_clean_png_bytes(), content_type="image/png")
        msg = so.send_chat_message(self.member_cm, room, plaintext="QA", attachment_file=image)
        file = msg.attachments.get()
        self.download(self.member_tt, self.server_admin, "api_v1:chat_attachment_download", file, Path(file.file.path).read_bytes())



class OrganizationContracts(Contract, pr.Phase3Base):
    def test_F0001_F0008_api_appointment(self):
        data = self.api(self.server_admin, "admin_assign_leadership", None, 201,
                        user_id=self.member_tt.pk, department_id=self.dept_tt.pk, position_code="DEPT_HEAD")
        appointment = Appointment.objects.get(pk=data["appointment_id"], user=self.member_tt, is_active=True)
        self.assertEqual(appointment.department_id, self.dept_tt.pk)
        ended = self.api(self.server_admin, "appointment_end", appointment, reason="QA term completed")
        appointment.refresh_from_db()
        self.assertFalse(ended["is_active"])
        self.assertFalse(appointment.is_active)
        self.assertIsNotNone(appointment.ended_at)

    def test_F0946_F0947_management(self):
        self.form(self.server_admin, "accounts:user_assign_leadership", [self.member_tt.pk],
                  department_id=self.dept_tt.pk, position_code="DEPT_HEAD")
        appointment = Appointment.objects.get(user=self.member_tt, is_active=True, position__code="DEPT_HEAD")
        self.form(self.server_admin, "accounts:user_end_leadership", [self.member_tt.pk, appointment.pk],
                  reason="QA term completed")
        appointment.refresh_from_db()
        self.assertFalse(appointment.is_active)
        self.assertIsNotNone(appointment.ended_at)

    def test_F1019_deputy(self):
        self.form(self.head_cm, "organization:department_appoint_deputy", [self.dept_cm.slug],
                  user_id=self.member_guitar.pk)
        self.assertTrue(Appointment.objects.filter(user=self.member_guitar, department=self.dept_cm,
                        position__code="DEPUTY_HEAD", is_active=True).exists())

    def test_F1022_F0062_delegate(self):
        self.form(self.head_cm, "organization:department_grant_bundle", [self.dept_cm.slug],
                  appointment_id=self.deputy_cm_appt.pk, bundle_code="BUNDLE_TASK_OPS", reason="QA delegation")
        grant = PermissionGrant.objects.get(bound_appointment=self.deputy_cm_appt,
                                            bundle_code="BUNDLE_TASK_OPS", is_active=True)
        data = self.api(self.head_cm, "permission_grant_revoke", grant, reason="QA revoke")
        grant.refresh_from_db()
        self.assertFalse(data["is_active"])
        self.assertFalse(grant.is_active)

    def test_F0074_F1023_skill(self):
        for api, user in ((True, self.member_guitar), (False, self.member_no_guitar)):
            row = UserSkill.objects.create(user=user, skill=self.skill_sound, proficiency="BEGINNER",
                                           verification_status="PENDING")
            if api:
                self.api(self.head_cm, "verify_user_skill", row, department_id=self.dept_cm.pk, approved=True)
            else:
                self.form(self.head_cm, "organization:department_verify_skill", [self.dept_cm.slug,row.pk],
                          decision="approve")
            row.refresh_from_db()
            self.assertEqual(row.verification_status, "VERIFIED")
            self.assertEqual(row.verified_by_id, self.head_cm.pk)

    def test_F1021_F0042_guest(self):
        from accounts.models import User
        guest = User.objects.create_user(username="qa_candidate", affiliation="PUBLIC")
        item = MembershipApplication.objects.create(user=guest, primary_department=self.dept_cm)
        self.form(self.head_cm, "organization:department_screen_application", [self.dept_cm.slug,item.pk],
                  screening_note="QA candidate screened")
        item.refresh_from_db()
        self.assertEqual(item.screened_by_id, self.head_cm.pk)
        data = self.api(self.chairman, "members_promote", None, 201, user_id=guest.pk, department_ids=[self.dept_cm.pk])
        guest.refresh_from_db()
        self.assertTrue(guest.has_active_club_access)
        self.assertEqual(data["departments"][0]["id"], self.dept_cm.pk)


class OrganizerContracts(Contract, TestCase):
    setUp = organizing_tests.TaskTests.setUp

    def test_F0896_F0897_department(self):
        from organizing.models import Department, Task
        dep = Department.objects.create(name="QA", slug="qa")
        task = Task.objects.create(event=self.event, title="QA", department=dep,
                                   deadline=timezone.now()+timedelta(hours=1))
        # V8, quyết định 07: Admin hoặc Chủ nhiệm sửa cơ cấu; ngừng hoạt động không xoá Ban và việc của Ban.
        from accounts.models import Role, User
        from organization.models import Department as Official
        root = User.objects.create_user("qa_root", password="x", role=Role.ADMIN)
        self.form(root, "organizing:department_update", [dep.slug], name="QA updated",
                  display_order=1, icon="bi-people", short_description="QA department")
        dep.refresh_from_db()
        self.assertEqual((dep.name, dep.canonical.name), ("QA updated", "QA updated"))
        Official.objects.create(code="QA_OTHER", name="QA khác", slug="qa-khac")
        self.form(root, "organizing:department_delete", [dep.slug], reason="Kết thúc thử nghiệm")
        self.assertTrue(Department.objects.active().filter(pk=dep.pk).exists())
        task.status = "DONE"
        task.save()
        self.form(root, "organizing:department_delete", [dep.slug], reason="Kết thúc thử nghiệm")
        self.assertFalse(Department.objects.active().filter(pk=dep.pk).exists())
        task.refresh_from_db()
        self.assertEqual(task.department_id, dep.pk)

    def test_F0901_F0903_receipt(self):
        from organizing.models import Expense
        image = so._make_clean_png_bytes()
        expense = Expense.objects.create(event=self.event, title="QA", amount=1000,
            receipt=SimpleUploadedFile("qa.png", image, content_type="image/png"))
        self.form(self.lead, "organizing:expense_update", [expense.pk], title="QA adjusted",
                  amount=2000, category=expense.category, spent_on=expense.spent_on.isoformat())
        expense.refresh_from_db()
        self.assertEqual(expense.amount, 2000)
        url = reverse("organizing:private_vault_receipt", args=[expense.receipt.name])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(b"".join(response.streaming_content), image)
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(url).status_code, 403)

    @override_settings(AI_PROVIDER="mock")
    def test_F0908_F0907_report(self):
        from organizing.models import EventPostMortem
        self.form(self.lead, "organizing:report_generate", [self.event.pk])
        report = EventPostMortem.objects.get(event=self.event)
        self.assertTrue(report.markdown_content)
        page = self.client.get(reverse("organizing:report_markdown", args=[self.event.pk]))
        self.assertEqual(page.status_code, 200)
        self.assertEqual(page.content.decode(), report.markdown_content)
        self.assertIn(".md", page["Content-Disposition"])

    def test_F0925_feedback(self):
        from unittest.mock import patch
        from feedback.models import Feedback, FeedbackSummary
        Feedback.objects.create(user=self.staff, event=self.event, rating=4, content="QA stage")
        with patch("aiassist.services._ask_ai", return_value={"positive":"QA stage","negative":"QA","suggestions":"QA"}):
            self.form(self.lead, "feedback:ai_summarize", [self.event.pk])
        summary = FeedbackSummary.objects.get(event=self.event)
        self.assertEqual(summary.feedback_count, 1)
        self.assertEqual(summary.positive, "QA stage")

    def admin_login(self):
        from accounts.models import User
        self.client_user = User.objects.create_superuser(username="qa_owner", password=None)
        self.client.force_login(self.client_user)

    def test_F0460_autocomplete(self):
        from django.contrib.auth.models import Group
        selected = Group.objects.create(name="QA chosen")
        Group.objects.create(name="QA hidden")
        self.admin_login()
        result = self.client.get(reverse("admin:autocomplete"), dict(app_label="accounts", model_name="user",
                                 field_name="groups", term="chosen"))
        self.assertEqual(result.status_code, 200)
        self.assertEqual([row["id"] for row in result.json()["results"]], [str(selected.pk)])

    @override_settings(MUSIC_COACH_RESEARCH_ENABLED=True, KMG_ENV="test")
    def test_F0986_lab(self):
        self.admin_login()
        url = reverse("aiassist:research_experiments")
        page = self.client.get(url)
        self.assertEqual(page.status_code, 200)
        self.assertIn("form", page.context)
        self.assertEqual(list(page.context["selected"]), [])
        self.client.force_login(self.other_staff)
        self.assertEqual(self.client.get(url).status_code, 403)

    @override_settings(AI_PROVIDER="mock", AI_API_KEY="")
    def test_F0971_pipeline(self):
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from django.core.management import call_command
        from aiassist.models import ClubKnowledge
        self.admin_login()
        with TemporaryDirectory() as td:
            def run(name, **opts):
                self.assertEqual(name, "run_training_pipeline")
                return call_command(name, output_dir=td, **opts)
            with patch("aiassist.views.call_command", side_effect=run):
                self.form(self.client_user, "aiassist:studio_run_pipeline", [])
            self.assertTrue(ClubKnowledge.objects.exists())
            self.assertGreaterEqual(len(list(Path(td).glob("*.jsonl"))), 2)
