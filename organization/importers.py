"""Nhập dữ liệu tổ chức theo lô đã kiểm tra và phê duyệt."""
from __future__ import annotations

import csv
from dataclasses import dataclass, field
from datetime import date, datetime, timezone as utc_timezone
from functools import partial
import hashlib
from io import BytesIO, StringIO
import json
from pathlib import Path
import re
import tempfile
import xml.etree.ElementTree as ET
import zipfile

from django.conf import settings
from django.core import signing
from django.core.exceptions import ObjectDoesNotExist, PermissionDenied, ValidationError
from django.core.management.base import CommandError
from django.core.serializers.json import DjangoJSONEncoder
from django.core.validators import validate_email, validate_slug
from django.db import DatabaseError, connection, transaction
from django.db.migrations.recorder import MigrationRecorder
from django.db.models import Q
from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime

from accounts.models import AccountStatus, Affiliation, Role, User, canonical_email, is_valid_phone_number, normalize_phone_number
from organization.models import (
    Appointment, ClubMembership, ClubMembershipStatus, Department, DepartmentMembership,
    DeptMembershipStatus, LifecycleEventType, MemberLifecycleEvent, MembershipApplication,
    Permission, PermissionGrant, PolicyVersion, Position, PositionCode, PositionPermission, ScopeType, Skill, SkillCategory, SkillProficiency,
    SkillVerificationStatus, UserSkill,
)
from organization.permissions import PermissionEngine
from organization.services import GovernanceError, _generate_next_member_code, appoint_officer, appointing_permission, record_lifecycle_event

HEADERS = {
    "structure": "department_code department_name slug short_description is_demo display_order skill_category_code skill_category_name skill_code skill_name",
    "members": "username full_name display_name email mssv phone affiliation school role department_code member_code membership_status joined_at note",
    "appointments": "username_or_email username position_code department_code term_label title_note ends_at",
    "skills": "username_or_email username skill_code proficiency experience_note evidence_note verified_by",
    "history": "username_or_email username event_type title department_code note occurred_at",
}
SUPPORTED_KINDS = tuple(HEADERS)
TEXT_CELLS = {
    "username", "username_or_email", "department_code", "skill_category_code", "skill_code",
    "position_code", "slug", "member_code", "mssv", "phone", "email", "verified_by",
    "joined_at", "ends_at", "occurred_at",
}
SOURCE_LIMIT = 5 * 1024 * 1024
APPROVAL_SALT = "kmg.organization.import.v2"
STATE_MODELS = (
    User, User.groups.through, User.user_permissions.through, Department, ClubMembership,
    DepartmentMembership, MembershipApplication, Position, Appointment, MemberLifecycleEvent,
    SkillCategory, Skill, UserSkill, PolicyVersion, Permission, PositionPermission, PermissionGrant,
    PermissionGrant.custom_permissions.through,
)


class RowError(CommandError):
    """Lỗi nhập liệu với thông tin cố định, không chứa giá trị nguồn."""

    def __init__(self, code, field_name="", row=0):
        self.code, self.field_name, self.row = code, field_name, row
        super().__init__(code)


@dataclass
class ImportReport:
    """Báo cáo một lần nhập tệp: số dòng thêm, sửa, bỏ qua, bị loại, kèm lỗi theo từng dòng."""
    kind: str
    dry_run: bool
    total_rows: int = 0
    created: int = 0
    updated: int = 0
    skipped: int = 0
    rejected: int = 0
    duplicates: int = 0
    rolled_back: int = 0
    reconciled: int = 0
    attempted: int = 0
    planned: dict = field(default_factory=lambda: dict.fromkeys(("created", "updated", "skipped"), 0))
    errors: list = field(default_factory=list)
    manifest: dict = field(default_factory=dict)
    approval_token: str = ""

    @property
    def ok(self):
        return not self.errors

    def add_error(self, row, code, field_name=""):
        self.errors.append({"row": row, "field": field_name, "code": code})
        if code == "DUPLICATE":
            self.duplicates += 1
        self.rejected = len({thong_bao_loi["row"] for thong_bao_loi in self.errors if thong_bao_loi["row"] > 1})

    def as_dict(self):
        return {**vars(self), "ok": self.ok, "error_count": len(self.errors)}


@dataclass
class TableRow:
    number: int
    values: dict
    numeric: set


def _col_index(cell_ref: str) -> int:
    ket_qua_khop = re.fullmatch(r"([A-Z]{1,3})[1-9][0-9]*", cell_ref)
    if not ket_qua_khop:
        raise RowError("INVALID_WORKBOOK")
    vi_tri = 0
    for chu_cai in ket_qua_khop[1]:
        vi_tri = vi_tri * 26 + ord(chu_cai) - ord("A") + 1
    if vi_tri > 128:
        raise RowError("TOO_MANY_COLUMNS")
    return vi_tri - 1


def _tabular_rows(matrix, kind=None):
    """Đổi bảng thô thành các dòng có tên cột.
    Từ chối cột trùng hoặc cột lạ, dòng thừa ô và ô chứa công thức, vì công thức trong tệp lạ có thể gây hại.
    """
    if not matrix:
        raise RowError("MISSING_HEADER", row=1)
    ds_dong_dau = [gia_tri.strip() for gia_tri in matrix[0][1]]
    if not all(ds_dong_dau) or len(ds_dong_dau) != len(set(ds_dong_dau)):
        raise RowError("DUPLICATE_OR_EMPTY_HEADER", row=1)
    if kind and set(ds_dong_dau) - set(HEADERS[kind].split()):
        raise RowError("UNKNOWN_HEADER", row=1)
    ds_dong_du_lieu = []
    for so, ds_gia_tri, dang_so in matrix[1:]:
        if not any(ds_gia_tri):
            continue
        if len(ds_gia_tri) > len(ds_dong_dau):
            raise RowError("EXTRA_CELL", row=so)
        if any(gia_tri.startswith("=") for gia_tri in ds_gia_tri):
            raise RowError("FORMULA_UNSUPPORTED", row=so)
        ds_dong_du_lieu.append(TableRow(so, dict(zip(ds_dong_dau, ds_gia_tri)), {ds_dong_dau[i] for i in dang_so}))
    return ds_dong_du_lieu


def _xlsx_rows(content):
    """Đọc tệp XLSX bằng thư viện chuẩn, chỉ nhận tệp có đúng một trang tính và giới hạn kích thước sau khi giải nén."""
    ns = "{" + "http://schemas.openxmlformats.org/spreadsheetml/2006/main" + "}"
    with zipfile.ZipFile(BytesIO(content)) as so_tinh_excel:
        if sum(muc.file_size for muc in so_tinh_excel.infolist()) > 4 * SOURCE_LIMIT:
            raise RowError("SOURCE_TOO_LARGE")
        ds_ten = so_tinh_excel.namelist()
        sheets = [ten for ten in ds_ten if re.fullmatch(r"xl/worksheets/sheet[0-9]+\.xml", ten)]
        if len(sheets) != 1:
            raise RowError("ONE_WORKSHEET_REQUIRED")
        dung_chung = []
        if "xl/sharedStrings.xml" in ds_ten:
            nut_goc = ET.fromstring(so_tinh_excel.read("xl/sharedStrings.xml"))
            dung_chung = ["".join(t.text or "" for t in si.iter(ns + "t")) for si in nut_goc.findall(ns + "si")]
        sheet = ET.fromstring(so_tinh_excel.read(sheets[0]))
    ds_dong_du_lieu = []
    for so_thu_tu, dong_du_lieu in enumerate(sheet.iter(ns + "row"), 1):
        so = int(dong_du_lieu.get("r", so_thu_tu))
        cac_o, dang_so = {}, set()
        for o_tinh in dong_du_lieu.findall(ns + "c"):
            cot = _col_index(o_tinh.get("r", ""))
            if cot in cac_o:
                raise RowError("DUPLICATE_CELL", row=so)
            if o_tinh.find(ns + "f") is not None:
                raise RowError("FORMULA_UNSUPPORTED", row=so)
            kieu = o_tinh.get("t", "n")
            gia_tri = o_tinh.findtext(ns + "v") or ""
            if kieu == "s":
                vi_tri = int(gia_tri)
                if not 0 <= vi_tri < len(dung_chung):
                    raise RowError("INVALID_WORKBOOK", row=so)
                gia_tri = dung_chung[vi_tri]
            elif kieu == "inlineStr":
                gia_tri = "".join(t.text or "" for t in o_tinh.iter(ns + "t"))
            elif kieu == "e":
                raise RowError("CELL_ERROR", row=so)
            elif kieu in {"n", "b", "d"} and gia_tri:
                dang_so.add(cot)
            cac_o[cot] = gia_tri.strip()
        if cac_o:
            ds_dong_du_lieu.append((so, [cac_o.get(i, "") for i in range(max(cac_o) + 1)], dang_so))
    return ds_dong_du_lieu


def _read_rows(content, suffix, kind=None):
    """Chọn cách đọc theo đuôi tệp CSV hoặc XLSX, trả về cùng một dạng dòng."""
    try:
        if suffix == ".csv":
            bo_doc = csv.reader(StringIO(content.decode("utf-8-sig"), newline=""), strict=True)
            ma_tran = []
            while True:
                so = bo_doc.line_num + 1
                ds_gia_tri = next(bo_doc, None)
                if ds_gia_tri is None:
                    break
                ma_tran.append((so, [gia_tri.strip() for gia_tri in ds_gia_tri], set()))
        elif suffix == ".xlsx":
            ma_tran = _xlsx_rows(content)
        else:
            raise RowError("UNSUPPORTED_FORMAT")
        return _tabular_rows(ma_tran, kind)
    except (UnicodeError, csv.Error, ET.ParseError, zipfile.BadZipFile, ValueError) as exc:
        raise RowError("INVALID_SOURCE") from exc


def _read_source(file_path):
    try:
        with Path(file_path).open("rb") as tep:
            noi_dung = tep.read(SOURCE_LIMIT + 1)
    except OSError as exc:
        raise RowError("SOURCE_UNAVAILABLE") from exc
    if len(noi_dung) > SOURCE_LIMIT:
        raise RowError("SOURCE_TOO_LARGE")
    return noi_dung


def _read_xlsx_stdlib(path):
    return [dong_du_lieu.values for dong_du_lieu in _read_rows(_read_source(path), ".xlsx")]


def read_tabular_file(file_path):
    duong_dan = Path(file_path)
    return [dong_du_lieu.values for dong_du_lieu in _read_rows(_read_source(duong_dan), duong_dan.suffix.lower())]


def _parse_dt(raw, *, default_now=False, field_name=""):
    """Đọc ngày giờ ISO; chỉ có ngày thì tính là 9 giờ sáng, thiếu múi giờ thì dùng múi giờ của hệ thống."""
    if not raw:
        return timezone.now() if default_now else None
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
            ngay = date.fromisoformat(raw)
            return timezone.make_aware(datetime(ngay.year, ngay.month, ngay.day, 9))
        da_phan_tich = parse_datetime(raw)
        if da_phan_tich:
            return da_phan_tich if timezone.is_aware(da_phan_tich) else timezone.make_aware(da_phan_tich)
    except ValueError:
        pass
    raise RowError("INVALID_ISO_DATE", field_name)


def _get(row, key, limit, *, required=False, default=""):
    gia_tri = row.get(key) or default
    if required and not gia_tri:
        raise RowError("REQUIRED", key)
    if len(gia_tri) > limit:
        raise RowError("TOO_LONG", key)
    return gia_tri


def _enum(row, key, choices, default=""):
    gia_tri = (row.get(key) or default).upper()
    if gia_tri not in choices:
        raise RowError("INVALID_ENUM", key)
    return gia_tri


def _lookup(model, key, value, field_name, *, required=True):
    tim_thay = list(model.objects.filter(**{key: value}).order_by("pk")[:2])
    if len(tim_thay) > 1 or (tim_thay and str(getattr(tim_thay[0], key)).casefold() != str(value).casefold()):
        raise RowError("AMBIGUOUS_KEY", field_name)
    if required and not tim_thay:
        raise RowError("NOT_FOUND", field_name)
    return tim_thay[0] if tim_thay else None


def _resolve_user(value, key="username_or_email", *, allow_email=True):
    """Tìm đúng một người theo tên đăng nhập hoặc email; không thấy hoặc khớp nhiều người đều là lỗi, không đoán."""
    tu_tim = Q(username__iexact=value)
    email = canonical_email(value) if allow_email else None
    if email:
        tu_tim |= Q(normalized_email=value.lower()) | Q(email_canonical=email)
    ds_ung_vien = list(User.objects.filter(tu_tim).order_by("pk")[:2])
    if not ds_ung_vien:
        raise RowError("NOT_FOUND", key)
    if len(ds_ung_vien) != 1 or (
        ds_ung_vien[0].username.casefold() != value.casefold()
        and (email is None or ds_ung_vien[0].email_canonical != email)
    ):
        raise RowError("AMBIGUOUS_KEY", key)
    return ds_ung_vien[0]


def _target_user(row):
    """Xác định thành viên mà dòng này nói tới; các cột định danh phải cùng chỉ về một người."""
    danh_tinh = _get(row, "username_or_email", 254)
    ten_dang_nhap = _get(row, "username", 150)
    if danh_tinh and ten_dang_nhap:
        nguoi_dung = _resolve_user(ten_dang_nhap, "username", allow_email=False)
        if _resolve_user(danh_tinh).pk != nguoi_dung.pk:
            raise RowError("IDENTITY_CONFLICT", "username_or_email")
        return nguoi_dung
    if ten_dang_nhap:
        return _resolve_user(ten_dang_nhap, "username")
    if danh_tinh:
        return _resolve_user(danh_tinh)
    raise RowError("REQUIRED", "username_or_email" if "username_or_email" in row else "username")


def _department(row):
    ma = _get(row, "department_code", 32).upper()
    return _lookup(Department, "code", ma, "department_code") if ma else None


def _reserve(seen, field_name, value):
    if not value:
        return
    if isinstance(value, str) and connection.vendor == "mysql":
        with connection.cursor() as cursor:
            cursor.execute("SELECT HEX(WEIGHT_STRING(CONVERT(%s USING utf8mb4) COLLATE utf8mb4_0900_ai_ci))", [value])
            value = cursor.fetchone()[0]
    khoa = (field_name, value)
    if khoa in seen:
        raise RowError("DUPLICATE", field_name)
    seen[khoa] = None


def _matches(obj, values):
    return all(getattr(obj, khoa) == gia_tri for khoa, gia_tri in values.items())


@dataclass
class Change:
    outcome: str
    apply: object = None
    reconcile: object = None


def _verify_values(obj, expected):
    try:
        obj.refresh_from_db()
    except ObjectDoesNotExist as exc:
        raise RowError("CONTENT_MISMATCH") from exc
    if not _matches(obj, expected):
        raise RowError("CONTENT_MISMATCH")


def _update_values(obj, values):
    for khoa, gia_tri in values.items():
        setattr(obj, khoa, gia_tri)
    obj.save(update_fields=list(values))


def _save_values(model, existing, values):
    if existing:
        _update_values(existing, values)
        doi_tuong = existing
    else:
        doi_tuong = model.objects.create(**values)
    _verify_values(doi_tuong, values)
    return doi_tuong


def _structure(row, seen, update):
    """Lập thay đổi cho một dòng cơ cấu: Ban, nhóm kỹ năng và kỹ năng.
    Hàm chỉ kiểm tra và trả về việc cần làm; việc ghi dữ liệu diễn ra sau, khi cả tệp không còn lỗi.
    """
    ma = _get(row, "department_code", 32, required=True).upper()
    duong_dan_ngan = _get(row, "slug", 80, required=True).lower()
    try:
        validate_slug(duong_dan_ngan)
        thu_tu = int(row.get("display_order") or 10)
        if not 0 <= thu_tu <= 32767:
            raise ValueError
    except ValidationError as exc:
        raise RowError("INVALID_FORMAT", "slug") from exc
    except ValueError as exc:
        raise RowError("INVALID_INTEGER", "display_order") from exc
    ban_mau = _enum(row, "is_demo", ("0", "1", "TRUE", "FALSE", "YES", "NO"), "FALSE")
    _reserve(seen, "department_code", ma)
    _reserve(seen, "slug", duong_dan_ngan)
    da_co = _lookup(Department, "code", ma, "department_code", required=False)
    ten = _get(row, "department_name", 120, required=True)
    mo_ta = _get(row, "short_description", 255)
    if (da_co and da_co.slug != duong_dan_ngan) or Department.objects.filter(slug=duong_dan_ngan).exclude(pk=getattr(da_co, "pk", None)).exists():
        raise RowError("IDENTITY_CONFLICT", "slug")
    ds_gia_tri = {"name": ten}
    if mo_ta or not da_co:
        ds_gia_tri["short_description"] = mo_ta
    if not da_co:
        ds_gia_tri.update(code=ma, slug=duong_dan_ngan, is_demo=ban_mau in {"1", "TRUE", "YES"}, display_order=thu_tu)
    ma_hang_muc = _get(row, "skill_category_code", 32).upper()
    ten_hang_muc = _get(row, "skill_category_name", 80)
    ma_ky_nang = _get(row, "skill_code", 40).upper()
    ten_ky_nang = _get(row, "skill_name", 80)
    if bool(ma_hang_muc) != bool(ten_hang_muc) or bool(ma_ky_nang) != bool(ten_ky_nang) or (ma_ky_nang and not ma_hang_muc):
        raise RowError("REQUIRED_PAIR", "skill_category_code")
    _reserve(seen, "skill_category_code", ma_hang_muc)
    _reserve(seen, "skill_code", ma_ky_nang)
    phan_loai = _lookup(SkillCategory, "code", ma_hang_muc, "skill_category_code", required=False) if ma_hang_muc else None
    ky_nang = _lookup(Skill, "code", ma_ky_nang, "skill_code", required=False) if ma_ky_nang else None
    if (phan_loai and (phan_loai.department_id != getattr(da_co, "pk", None) or phan_loai.name != ten_hang_muc)
            or ky_nang and (ky_nang.category_id != getattr(phan_loai, "pk", None) or ky_nang.name != ten_ky_nang)):
        raise RowError("IDENTITY_CONFLICT", "skill_code")
    da_doi = da_co and update and (not _matches(da_co, ds_gia_tri) or (ma_hang_muc and not phan_loai) or (ma_ky_nang and not ky_nang))
    if da_co and not da_doi:
        return Change("skipped")

    def apply():
        ban = _save_values(Department, da_co, ds_gia_tri)
        noi_den = phan_loai
        if ma_hang_muc and not noi_den:
            noi_den = _save_values(SkillCategory, None, {"code": ma_hang_muc, "name": ten_hang_muc, "department": ban})
        if ma_ky_nang and not ky_nang:
            _save_values(Skill, None, {"code": ma_ky_nang, "name": ten_ky_nang, "category": noi_den})

    return Change("updated" if da_co else "created", apply)


def _members(row, seen, update):
    """Lập thay đổi cho một dòng thành viên: tạo hồ sơ mới hoặc bổ sung hồ sơ đã có.
    Tài khoản mới không có mật khẩu dùng được, người đó phải tự đặt lại.
    """
    ten_dang_nhap = _get(row, "username", 150, required=True)
    ho_ten = _get(row, "full_name", 120, required=True)
    try:
        User._meta.get_field("username").run_validators(ten_dang_nhap)
    except ValidationError as exc:
        raise RowError("INVALID_FORMAT", "username") from exc
    email = _get(row, "email", 254).lower()
    if email:
        try:
            validate_email(email)
        except ValidationError as exc:
            raise RowError("INVALID_FORMAT", "email") from exc
    so_dien_thoai = _get(row, "phone", 32)
    if so_dien_thoai and not is_valid_phone_number(so_dien_thoai):
        raise RowError("INVALID_FORMAT", "phone")
    mssv = _get(row, "mssv", 20)
    ma_thanh_vien = _get(row, "member_code", 24)
    _enum(row, "role", (Role.MEMBER,), Role.MEMBER)
    trang_thai = _enum(row, "membership_status", ClubMembershipStatus.values, ClubMembershipStatus.ACTIVE)
    don_vi_cong_tac = _enum(row, "affiliation", Affiliation.values, Affiliation.KMA)
    ban = _department(row)
    da_tham_gia = row.get("joined_at")
    try:
        tham_gia_luc = date.fromisoformat(da_tham_gia) if da_tham_gia and re.fullmatch(r"\d{4}-\d{2}-\d{2}", da_tham_gia) else None
        if da_tham_gia and tham_gia_luc is None:
            raise ValueError
    except ValueError as exc:
        raise RowError("INVALID_ISO_DATE", "joined_at") from exc
    ghi_chu = _get(row, "note", 255)
    da_co = _lookup(User, "username", ten_dang_nhap, "username", required=False)
    if User.objects.filter(username__iexact=ten_dang_nhap).exclude(pk=getattr(da_co, "pk", None)).exists():
        raise RowError("AMBIGUOUS_KEY", "username")
    _reserve(seen, "username", ten_dang_nhap.casefold())
    for dong_dau, khoa, gia_tri in (
        ("email", "email_canonical", canonical_email(email)), ("mssv", "mssv", mssv),
        ("phone", "normalized_phone", normalize_phone_number(so_dien_thoai)),
    ):
        _reserve(seen, dong_dau, gia_tri)
        if gia_tri and User.objects.filter(**{khoa: gia_tri}).exclude(pk=getattr(da_co, "pk", None)).exists():
            raise RowError("IDENTITY_CONFLICT", dong_dau)
        if da_co and gia_tri and getattr(da_co, khoa) != gia_tri:
            raise RowError("IDENTITY_CONFLICT", dong_dau)
    _reserve(seen, "member_code", ma_thanh_vien.casefold())
    if ma_thanh_vien and ClubMembership.objects.filter(member_code=ma_thanh_vien).exclude(user_id=getattr(da_co, "pk", None)).exists():
        raise RowError("IDENTITY_CONFLICT", "member_code")
    ds_gia_tri = {"full_name": ho_ten}
    for ten, do_dai in (("display_name", 120), ("school", 120)):
        gia_tri = _get(row, ten, do_dai)
        if gia_tri:
            ds_gia_tri[ten] = gia_tri
    if da_co:
        if ma_thanh_vien and not ClubMembership.objects.filter(user=da_co, member_code=ma_thanh_vien).exists():
            raise RowError("IDENTITY_CONFLICT", "member_code")
        # Hồ sơ hiện hữu chỉ cho phép sửa trường trình bày; quyền và quan hệ Ban đi qua workflow nghiệp vụ.
        if not update or _matches(da_co, ds_gia_tri):
            return Change("skipped")
        mong_doi = {
            "display_name": da_co.display_name,
            "school": da_co.school,
            **ds_gia_tri,
        }
        return Change("updated", partial(_update_values, da_co, ds_gia_tri), partial(_verify_values, da_co, mong_doi))
    if not tham_gia_luc:
        raise RowError("REQUIRED", "joined_at")
    if ban and trang_thai != ClubMembershipStatus.ACTIVE:
        raise RowError("MEMBERSHIP_NOT_ACTIVE", "department_code")

    gia_tri_nguoi_dung = {
        "username": ten_dang_nhap,
        "email": email,
        "phone": so_dien_thoai,
        "mssv": mssv or None,
        "affiliation": don_vi_cong_tac,
        "role": Role.MEMBER,
        "account_status": AccountStatus.UNVERIFIED,
        "display_name": "",
        "school": "",
        **ds_gia_tri,
    }
    nguoi_mong_doi = {
        **gia_tri_nguoi_dung,
        "normalized_phone": normalize_phone_number(so_dien_thoai),
        "normalized_email": email or None,
        "email_canonical": canonical_email(email),
        "email_verified_at": None,
        "phone_verified_at": None,
        "is_locked": False,
        "is_staff": False,
        "is_superuser": False,
    }
    da_ghi = []

    def apply():
        nguoi_dung = User(**gia_tri_nguoi_dung)
        nguoi_dung.set_unusable_password()
        nguoi_dung.save()
        da_ghi.append((nguoi_dung, nguoi_mong_doi))

        gia_tri_tu_cach = {
            "user": nguoi_dung,
            "member_code": ma_thanh_vien or _generate_next_member_code(tham_gia_luc.year),
            "status": trang_thai,
            "joined_at": tham_gia_luc,
        }
        tu_cach = ClubMembership.objects.create(**gia_tri_tu_cach)
        da_ghi.append((tu_cach, gia_tri_tu_cach))
        if ban:
            gia_tri_theo_ban = {"user": nguoi_dung, "department": ban, "status": DeptMembershipStatus.ACTIVE, "joined_at": tham_gia_luc}
            tu_cach_o_ban = DepartmentMembership.objects.create(**gia_tri_theo_ban)
            da_ghi.append((tu_cach_o_ban, gia_tri_theo_ban))

        gia_tri_su_kien = {
            "user": nguoi_dung, "event_type": LifecycleEventType.APPROVED_CLUB, "department": ban,
            "title": "Nhập hồ sơ thành viên KMG", "note": ghi_chu, "actor": None, "metadata": {},
        }
        su_kien = record_lifecycle_event(**gia_tri_su_kien)
        da_ghi.append((su_kien, {**gia_tri_su_kien, "created_at": su_kien.created_at}))

    def reconcile():
        for doi_tuong, mong_doi in da_ghi:
            _verify_values(doi_tuong, mong_doi)
        nguoi_dung = da_ghi[0][0]
        if nguoi_dung.has_usable_password():
            raise RowError("CONTENT_MISMATCH")

    return Change("created", apply, reconcile)


def _skills(row, seen, update):
    """Lập thay đổi cho một dòng kỹ năng của thành viên."""
    nguoi_dung = _target_user(row)
    ma = _get(row, "skill_code", 40, required=True).upper()
    ky_nang = _lookup(Skill, "code", ma, "skill_code")
    _reserve(seen, "skill_code", (nguoi_dung.pk, ky_nang.pk))
    trinh_do = _enum(row, "proficiency", SkillProficiency.values, SkillProficiency.INTERMEDIATE)
    if row.get("verified_by"):
        raise RowError("REQUIRES_GOVERNANCE", "verified_by")
    try:
        da_co = UserSkill.objects.get(user=nguoi_dung, skill=ky_nang)
    except UserSkill.DoesNotExist:
        da_co = None
    ghi_chu = _get(row, "experience_note", 255) or _get(row, "evidence_note", 255)
    ds_gia_tri = {"proficiency": trinh_do}
    if ghi_chu or not da_co:
        ds_gia_tri["experience_note"] = ghi_chu
    if da_co:
        if not update or _matches(da_co, ds_gia_tri):
            return Change("skipped")
        if da_co.verification_status != SkillVerificationStatus.SELF_DECLARED:
            raise RowError("REQUIRES_GOVERNANCE", "proficiency")
    else:
        ds_gia_tri.update(user=nguoi_dung, skill=ky_nang, verification_status=SkillVerificationStatus.SELF_DECLARED)
    return Change("updated" if da_co else "created", partial(_save_values, UserSkill, da_co, ds_gia_tri))


def _appointments(row, seen, actor):
    """Lập thay đổi cho một dòng bổ nhiệm; người duyệt phải thật sự có quyền bổ nhiệm chức vụ đó."""
    nguoi_dung = _target_user(row)
    ma = _enum(row, "position_code", PositionCode.values)
    chuc_vu = _lookup(Position, "code", ma, "position_code")
    ban = _department(row)
    nhiem_ky = _get(row, "term_label", 40, required=True)
    tieu_de = _get(row, "title_note", 120)
    luc_het = _parse_dt(row.get("ends_at"), field_name="ends_at")
    if (chuc_vu.scope_type == ScopeType.DEPARTMENT) != bool(ban) or chuc_vu.scope_type not in (ScopeType.CLUB, ScopeType.DEPARTMENT):
        raise RowError("SCOPE_MISMATCH", "department_code")
    if luc_het and luc_het <= timezone.now():
        raise RowError("INVALID_ISO_DATE", "ends_at")
    if not ClubMembership.objects.filter(user=nguoi_dung, status=ClubMembershipStatus.ACTIVE).exists():
        raise RowError("MEMBERSHIP_NOT_ACTIVE", "username_or_email")
    if ban and not DepartmentMembership.objects.filter(user=nguoi_dung, department=ban, status=DeptMembershipStatus.ACTIVE).exists():
        raise RowError("MEMBERSHIP_NOT_ACTIVE", "department_code")
    if ma in (PositionCode.DEPUTY_HEAD, PositionCode.CORE_MEMBER):
        duoc_phep = PermissionEngine.authorize(actor, "dept.deputy.appoint", department=ban, target_user=nguoi_dung)
        if not duoc_phep and not PermissionEngine.authorize(actor, "club.officer.appoint_deputy", target_user=nguoi_dung):
            raise RowError("APPROVER_FORBIDDEN", "position_code")
    elif not PermissionEngine.authorize(actor, appointing_permission(ma), target_user=nguoi_dung):
        raise RowError("APPROVER_FORBIDDEN", "position_code")
    _reserve(seen, "position_code", (nguoi_dung.pk, chuc_vu.pk, getattr(ban, "pk", None), nhiem_ky.casefold()))
    mong_doi = {"user": nguoi_dung, "position": chuc_vu, "department": ban, "term_label": nhiem_ky, "title_note": tieu_de}
    if luc_het:  # để trống thì hệ thống đặt nhiệm kỳ mặc định 12 tháng
        mong_doi["ends_at"] = luc_het
    ds_khop = list(Appointment.objects.filter(user=nguoi_dung, position=chuc_vu, department=ban, term_label=nhiem_ky)[:2])
    if ds_khop:
        if len(ds_khop) != 1 or not _matches(ds_khop[0], mong_doi):
            raise RowError("IDENTITY_CONFLICT", "term_label")
        return Change("skipped")
    if chuc_vu.is_singleton:
        pham_vi = f"{chuc_vu.scope_type}:{getattr(ban, 'pk', 0)}:0:{chuc_vu.code}"
        _reserve(seen, "position_code", pham_vi)
        if Appointment.objects.filter(singleton_active_key=pham_vi).exists():
            raise RowError("IDENTITY_CONFLICT", "position_code")

    def apply():
        ket_qua = appoint_officer(actor=actor, target_user=nguoi_dung, position=chuc_vu, department=ban,
                                  term_label=nhiem_ky, title_note=tieu_de, ends_at=luc_het)
        ket_qua.refresh_from_db()
        if not _matches(ket_qua, mong_doi) or ket_qua.appointed_by_id != actor.pk:
            raise RowError("CONTENT_MISMATCH")

    return Change("created", apply)


def _history(row, seen):
    """Lập thay đổi cho một dòng lịch sử thành viên; dòng đã nhập trước đó được nhận ra và bỏ qua."""
    nguoi_dung = _target_user(row)
    duoc_phep = set(LifecycleEventType.values) - {
        LifecycleEventType.APPROVED_CLUB, LifecycleEventType.APPOINTED, LifecycleEventType.ROLE_ENDED,
    }
    loai_su_kien = _enum(row, "event_type", duoc_phep)
    ban = _department(row)
    tieu_de = _get(row, "title", 200, required=True)
    ghi_chu = _get(row, "note", 255)
    khi_nao = _parse_dt(_get(row, "occurred_at", 40, required=True), field_name="occurred_at")
    iso = khi_nao.astimezone(utc_timezone.utc).isoformat()
    khoa = _digest([nguoi_dung.pk, loai_su_kien, getattr(ban, "pk", None), tieu_de, iso])
    _reserve(seen, "occurred_at", khoa)
    ket_qua_khop = MemberLifecycleEvent.objects.filter(user=nguoi_dung, metadata__import_key=khoa)
    if ket_qua_khop.exists():
        if ket_qua_khop.count() != 1 or not ket_qua_khop.filter(note=ghi_chu).exists():
            raise RowError("IDENTITY_CONFLICT", "occurred_at")
        return Change("skipped")
    sieu_du_lieu = {"imported": True, "occurred_at": iso, "import_key": khoa}
    mong_doi = {"user": nguoi_dung, "event_type": loai_su_kien, "department": ban, "title": tieu_de, "note": ghi_chu, "metadata": sieu_du_lieu}

    def apply():
        ket_qua = record_lifecycle_event(**mong_doi)
        ket_qua.refresh_from_db()
        if not _matches(ket_qua, mong_doi):
            raise RowError("CONTENT_MISMATCH")

    return Change("created", apply)


def _target_identity():
    """Chỉ cho nhập vào cơ sở dữ liệu kiểm thử tách riêng và trả về dấu nhận dạng của nó.
    Đây là chốt chặn để lệnh nhập không bao giờ ghi nhầm vào dữ liệu thật.
    """
    cau_hinh = connection.settings_dict
    ten = str(cau_hinh["NAME"])
    if settings.SETTINGS_MODULE != "config.settings_test" or settings.KMG_ENV == "prod":
        raise RowError("TARGET_NOT_ISOLATED")
    if (
        connection.vendor == "mysql"
        and cau_hinh.get("HOST") in ("127.0.0.1", "::1")
        and ten == str(cau_hinh.get("TEST", {}).get("NAME"))
        and re.fullmatch(r"test_[a-zA-Z0-9_]+", ten)
    ):
        with connection.cursor() as cursor:
            cursor.execute("SELECT DATABASE(), VERSION(), @@server_uuid, @@FOREIGN_KEY_CHECKS")
            dong_du_lieu = cursor.fetchone()
        if not dong_du_lieu or len(dong_du_lieu) != 4 or dong_du_lieu[0] != ten or not str(dong_du_lieu[1]).startswith("8.4.") or not dong_du_lieu[2] or dong_du_lieu[3] != 1:
            raise RowError("TARGET_IDENTITY_UNVERIFIED")
        return _digest(["mysql", cau_hinh["HOST"], cau_hinh.get("PORT"), *dong_du_lieu])
    if connection.vendor == "sqlite":
        duong_dan = Path(ten).resolve()
        if (duong_dan.parent.parent == Path(tempfile.gettempdir()).resolve() and duong_dan.parent.name.startswith("kmg-tests-")
                and duong_dan.name in ("base.sqlite3", "test.sqlite3") and duong_dan.is_file()):
            with connection.cursor() as cursor:
                cursor.execute("PRAGMA database_list")
                databases = {ten_csdl: tep for _, ten_csdl, tep in cursor.fetchall()}
            if databases.get("main") and Path(databases["main"]).resolve() == duong_dan:
                return _digest(["sqlite", str(duong_dan)])
    raise RowError("TARGET_NOT_ISOLATED")


def _digest(value):
    return hashlib.sha256(json.dumps(value, cls=DjangoJSONEncoder, sort_keys=True, default=str).encode()).hexdigest()


def _manifest(content, suffix, kind, update, actor, *, lock):
    """Chụp dấu vân tay của tệp nguồn, cấu trúc bảng và dữ liệu hiện có.
    Lượt chạy thật chỉ được duyệt khi dấu này giống hệt lúc chạy thử.
    """
    danh_tinh = _target_identity()
    luoc_do = sorted(MigrationRecorder(connection).applied_migrations())
    ds_bang = sorted(connection.introspection.table_names())
    if not luoc_do:
        raise RowError("TARGET_SCHEMA_UNVERIFIED")
    if connection.vendor == "mysql":
        with connection.cursor() as cursor:
            cursor.execute("SELECT TABLE_NAME, ENGINE FROM information_schema.tables WHERE TABLE_SCHEMA = DATABASE()")
            cac_bo_may = dict(cursor.fetchall())
        if any(cac_bo_may.get(bang_du_lieu) != "InnoDB" for bang_du_lieu in ds_bang):
            raise RowError("TARGET_SCHEMA_UNVERIFIED")
    bo_bam = hashlib.sha256()
    for mo_hinh in STATE_MODELS:
        ds_truong_du_lieu = [f.attname for f in mo_hinh._meta.concrete_fields]
        ds_dong_du_lieu = mo_hinh.objects.order_by("pk").values_list(*ds_truong_du_lieu)
        if lock:
            ds_dong_du_lieu = ds_dong_du_lieu.select_for_update()
        bo_bam.update(mo_hinh._meta.label.encode())
        for dong_du_lieu in ds_dong_du_lieu.iterator():
            bo_bam.update(bytes.fromhex(_digest(dong_du_lieu)))
    return {"source_sha256": hashlib.sha256(content).hexdigest(), "format": suffix,
            "schema_sha256": _digest([luoc_do, ds_bang]), "target_sha256": danh_tinh, "state_sha256": bo_bam.hexdigest(),
            "policy": "org-v3", "timezone": timezone.get_current_timezone_name(),
            "kind": kind, "update_existing": update, "actor": actor.pk if actor else None}


def _plan(kind, rows, report, update, actor):
    """Kiểm tra toàn bộ các dòng và gom lỗi theo số dòng; dòng lỗi không giữ chỗ các khóa đã đặt trước."""
    da_gap, ke_hoach = {}, []
    for dong_du_lieu in rows:
        so_truoc_day = len(da_gap)
        try:
            if dong_du_lieu.numeric & TEXT_CELLS:
                raise RowError("TEXT_CELL_REQUIRED", sorted(dong_du_lieu.numeric & TEXT_CELLS)[0])
            if kind == "appointments":
                thay_doi = _appointments(dong_du_lieu.values, da_gap, actor)
            elif kind == "history":
                thay_doi = _history(dong_du_lieu.values, da_gap)
            else:
                thay_doi = {"structure": _structure, "members": _members, "skills": _skills}[kind](dong_du_lieu.values, da_gap, update)
            report.planned[thay_doi.outcome] += 1
            ke_hoach.append((dong_du_lieu.number, thay_doi))
        except RowError as exc:
            while len(da_gap) > so_truoc_day:
                da_gap.popitem()
            report.add_error(dong_du_lieu.number, exc.code, exc.field_name)
    return ke_hoach


def run_org_import(*, kind, file_path, dry_run=True, update_existing=False, approve_by_username="",
                   approval_token="", actor=None):
    """Nhập một tệp dữ liệu tổ chức theo hai bước.
    Chạy thử (dry_run) kiểm tra và cấp mã duyệt có hạn một giờ; chạy thật phải kèm mã đó và dữ liệu chưa thay đổi.
    Mọi thay đổi nằm trong một giao dịch: hỏng một dòng thì hoàn tác tất cả.
    """
    bao_cao_tong_hop = ImportReport(kind if kind in SUPPORTED_KINDS else "", dry_run)
    da_ap_dung = 0
    dong_hien_tai = 0
    try:
        if kind not in SUPPORTED_KINDS:
            raise RowError("UNSUPPORTED_KIND")
        if kind == "appointments" and (
            not actor or not actor.pk or actor._state.adding or not actor.is_authenticated or not actor.is_active or actor.is_locked
            or (approve_by_username and actor.username != approve_by_username)
        ):
            raise RowError("APPROVER_REQUIRED")
        if not dry_run and not approval_token:
            raise RowError("APPROVAL_REQUIRED")
        duong_dan = Path(file_path)
        hau_to = duong_dan.suffix.lower()
        noi_dung = _read_source(duong_dan)
        ds_dong_du_lieu = _read_rows(noi_dung, hau_to, kind)
        bao_cao_tong_hop.total_rows = len(ds_dong_du_lieu)
        _target_identity()
        with transaction.atomic():
            bao_cao_tong_hop.manifest = _manifest(noi_dung, hau_to, kind, update_existing, actor, lock=not dry_run)
            if not dry_run:
                try:
                    da_duyet = signing.loads(approval_token, salt=APPROVAL_SALT, max_age=3600)
                except signing.BadSignature as exc:
                    raise RowError("INVALID_APPROVAL") from exc
                if da_duyet != bao_cao_tong_hop.manifest:
                    raise RowError("STALE_APPROVAL")
            if kind == "appointments":
                tra_cuu = User.objects.filter(pk=actor.pk, is_active=True, is_locked=False)
                try:
                    actor = tra_cuu.get()
                except User.DoesNotExist as exc:
                    raise RowError("APPROVER_REQUIRED") from exc
            ke_hoach = _plan(kind, ds_dong_du_lieu, bao_cao_tong_hop, update_existing, actor)
            if bao_cao_tong_hop.errors:
                return bao_cao_tong_hop
            if dry_run:
                bao_cao_tong_hop.approval_token = signing.dumps(bao_cao_tong_hop.manifest, salt=APPROVAL_SALT)
                return bao_cao_tong_hop
            for dong_hien_tai, thay_doi in ke_hoach:
                if thay_doi.apply:
                    bao_cao_tong_hop.attempted += 1
                    thay_doi.apply()
                    da_ap_dung += 1
            for dong_hien_tai, thay_doi in ke_hoach:
                if thay_doi.reconcile:
                    thay_doi.reconcile()
        bao_cao_tong_hop.created = bao_cao_tong_hop.planned["created"]
        bao_cao_tong_hop.updated = bao_cao_tong_hop.planned["updated"]
        bao_cao_tong_hop.skipped = bao_cao_tong_hop.planned["skipped"]
        bao_cao_tong_hop.reconciled = da_ap_dung
    except RowError as exc:
        bao_cao_tong_hop.add_error(exc.row or dong_hien_tai, exc.code, exc.field_name)
        bao_cao_tong_hop.rolled_back = da_ap_dung
    except (DatabaseError, ValidationError, PermissionDenied, GovernanceError):
        bao_cao_tong_hop.add_error(dong_hien_tai, "IMPORT_REJECTED")
        bao_cao_tong_hop.rolled_back = da_ap_dung
    return bao_cao_tong_hop
