"""Rà soát vai trò LEAD do các phiên bản trước tự nâng khi bổ nhiệm.

Trước V8, bổ nhiệm Chủ nhiệm / Phó chủ nhiệm / Trưởng ban ghi `role=LEAD` và không hạ lại khi
hết nhiệm kỳ. Từ V8 quyền điều hành đọc trực tiếp từ nhiệm kỳ. Lệnh này liệt kê tài khoản LEAD
có thể đến từ cơ chế cũ; mặc định chỉ đọc, `--apply` mới đưa về MEMBER.
"""
from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import Q

from accounts.models import LEAD_POSITION_CODES, AuditLog, Role, User
from organization.models import Appointment


class Command(BaseCommand):
    help = "Liệt kê (hoặc --apply: thu hồi) vai trò LEAD do bổ nhiệm cũ để lại"

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true", help="Đưa về MEMBER và ghi nhật ký")

    def handle(self, *args, apply=False, **options):
        derived = []
        for user in User.objects.filter(role=Role.LEAD, is_superuser=False).order_by("pk"):
            if not Appointment.objects.filter(
                user=user, position__code__in=LEAD_POSITION_CODES
            ).exists():
                continue
            # Vai trò được Admin gán riêng thì giữ nguyên, kể cả khi nhiệm kỳ đã kết thúc.
            granted = AuditLog.objects.filter(
                Q(target=str(user)[:200]) & Q(action="Gán role")
                & Q(note__endswith=f"-> {Role.LEAD.label}")
            ).exists()
            if not granted:
                derived.append(user)
        for user in derived:
            state = "đang giữ chức" if user.effective_position_codes & LEAD_POSITION_CODES else "đã hết nhiệm kỳ"
            self.stdout.write(f"- #{user.pk} {user.username}: {state}")
            if apply:
                with transaction.atomic():
                    user.role = Role.MEMBER
                    user.save(update_fields=["role"])
                    user.bump_authz_version()
                    AuditLog.write(None, "Chuẩn hoá vai trò LEAD", user, "Quyền điều hành theo nhiệm kỳ")
        verb = "Đã chuẩn hoá" if apply else "Cần xem xét"
        self.stdout.write(f"{verb}: {len(derived)} tài khoản")
