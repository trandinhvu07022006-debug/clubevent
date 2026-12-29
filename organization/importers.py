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
        self.rejected = len({error["row"] for error in self.errors if error["row"] > 1})

    def as_dict(self):
        return {**vars(self), "ok": self.ok, "error_count": len(self.errors)}


@dataclass
class TableRow:
    number: int
    values: dict
    numeric: set


def _col_index(cell_ref: str) -> int:
    match = re.fullmatch(r"([A-Z]{1,3})[1-9][0-9]*", cell_ref)
    if not match:
        raise RowError("INVALID_WORKBOOK")
    index = 0
    for letter in match[1]:
        index = index * 26 + ord(letter) - ord("A") + 1
    if index > 128:
        raise RowError("TOO_MANY_COLUMNS")
    return index - 1


def _tabular_rows(matrix, kind=None):
    if not matrix:
        raise RowError("MISSING_HEADER", row=1)
    headers = [value.strip() for value in matrix[0][1]]
    if not all(headers) or len(headers) != len(set(headers)):
        raise RowError("DUPLICATE_OR_EMPTY_HEADER", row=1)
    if kind and set(headers) - set(HEADERS[kind].split()):
        raise RowError("UNKNOWN_HEADER", row=1)
    rows = []
    for number, values, numeric in matrix[1:]:
        if not any(values):
            continue
        if len(values) > len(headers):
            raise RowError("EXTRA_CELL", row=number)
        if any(value.startswith("=") for value in values):
            raise RowError("FORMULA_UNSUPPORTED", row=number)
        rows.append(TableRow(number, dict(zip(headers, values)), {headers[i] for i in numeric}))
    return rows


def _xlsx_rows(content):
    ns = "{" + "http://schemas.openxmlformats.org/spreadsheetml/2006/main" + "}"
    with zipfile.ZipFile(BytesIO(content)) as workbook:
        if sum(item.file_size for item in workbook.infolist()) > 4 * SOURCE_LIMIT:
            raise RowError("SOURCE_TOO_LARGE")
        names = workbook.namelist()
        sheets = [name for name in names if re.fullmatch(r"xl/worksheets/sheet[0-9]+\.xml", name)]
        if len(sheets) != 1:
            raise RowError("ONE_WORKSHEET_REQUIRED")
        shared = []
        if "xl/sharedStrings.xml" in names:
            root = ET.fromstring(workbook.read("xl/sharedStrings.xml"))
            shared = ["".join(t.text or "" for t in si.iter(ns + "t")) for si in root.findall(ns + "si")]
        sheet = ET.fromstring(workbook.read(sheets[0]))
    rows = []
    for ordinal, row in enumerate(sheet.iter(ns + "row"), 1):
        number = int(row.get("r", ordinal))
        cells, numeric = {}, set()
        for cell in row.findall(ns + "c"):
            column = _col_index(cell.get("r", ""))
            if column in cells:
                raise RowError("DUPLICATE_CELL", row=number)
            if cell.find(ns + "f") is not None:
                raise RowError("FORMULA_UNSUPPORTED", row=number)
            kind = cell.get("t", "n")
            value = cell.findtext(ns + "v") or ""
            if kind == "s":
                index = int(value)
                if not 0 <= index < len(shared):
                    raise RowError("INVALID_WORKBOOK", row=number)
                value = shared[index]
            elif kind == "inlineStr":
                value = "".join(t.text or "" for t in cell.iter(ns + "t"))
            elif kind == "e":
                raise RowError("CELL_ERROR", row=number)
            elif kind in {"n", "b", "d"} and value:
                numeric.add(column)
            cells[column] = value.strip()
        if cells:
            rows.append((number, [cells.get(i, "") for i in range(max(cells) + 1)], numeric))
    return rows


def _read_rows(content, suffix, kind=None):
    try:
        if suffix == ".csv":
            reader = csv.reader(StringIO(content.decode("utf-8-sig"), newline=""), strict=True)
            matrix = []
            while True:
                number = reader.line_num + 1
                values = next(reader, None)
                if values is None:
                    break
                matrix.append((number, [value.strip() for value in values], set()))
        elif suffix == ".xlsx":
            matrix = _xlsx_rows(content)
        else:
            raise RowError("UNSUPPORTED_FORMAT")
        return _tabular_rows(matrix, kind)
    except (UnicodeError, csv.Error, ET.ParseError, zipfile.BadZipFile, ValueError) as exc:
        raise RowError("INVALID_SOURCE") from exc


def _read_source(file_path):
    try:
        with Path(file_path).open("rb") as file:
            content = file.read(SOURCE_LIMIT + 1)
    except OSError as exc:
        raise RowError("SOURCE_UNAVAILABLE") from exc
    if len(content) > SOURCE_LIMIT:
        raise RowError("SOURCE_TOO_LARGE")
    return content


def _read_xlsx_stdlib(path):
    return [row.values for row in _read_rows(_read_source(path), ".xlsx")]


def read_tabular_file(file_path):
    path = Path(file_path)
    return [row.values for row in _read_rows(_read_source(path), path.suffix.lower())]


def _parse_dt(raw, *, default_now=False, field_name=""):
    if not raw:
        return timezone.now() if default_now else None
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
            day = date.fromisoformat(raw)
            return timezone.make_aware(datetime(day.year, day.month, day.day, 9))
        parsed = parse_datetime(raw)
        if parsed:
            return parsed if timezone.is_aware(parsed) else timezone.make_aware(parsed)
    except ValueError:
        pass
    raise RowError("INVALID_ISO_DATE", field_name)


def _get(row, key, limit, *, required=False, default=""):
    value = row.get(key) or default
    if required and not value:
        raise RowError("REQUIRED", key)
    if len(value) > limit:
        raise RowError("TOO_LONG", key)
    return value


def _enum(row, key, choices, default=""):
    value = (row.get(key) or default).upper()
    if value not in choices:
        raise RowError("INVALID_ENUM", key)
    return value


def _lookup(model, key, value, field_name, *, required=True):
    found = list(model.objects.filter(**{key: value}).order_by("pk")[:2])
    if len(found) > 1 or (found and str(getattr(found[0], key)).casefold() != str(value).casefold()):
        raise RowError("AMBIGUOUS_KEY", field_name)
    if required and not found:
        raise RowError("NOT_FOUND", field_name)
    return found[0] if found else None


def _resolve_user(value, key="username_or_email", *, allow_email=True):
    query = Q(username__iexact=value)
    email = canonical_email(value) if allow_email else None
    if email:
        query |= Q(normalized_email=value.lower()) | Q(email_canonical=email)
    candidates = list(User.objects.filter(query).order_by("pk")[:2])
    if not candidates:
        raise RowError("NOT_FOUND", key)
    if len(candidates) != 1 or (
        candidates[0].username.casefold() != value.casefold()
        and (email is None or candidates[0].email_canonical != email)
    ):
        raise RowError("AMBIGUOUS_KEY", key)
    return candidates[0]


def _target_user(row):
    identity = _get(row, "username_or_email", 254)
    username = _get(row, "username", 150)
    if identity and username:
        user = _resolve_user(username, "username", allow_email=False)
        if _resolve_user(identity).pk != user.pk:
            raise RowError("IDENTITY_CONFLICT", "username_or_email")
        return user
    if username:
        return _resolve_user(username, "username")
    if identity:
        return _resolve_user(identity)
    raise RowError("REQUIRED", "username_or_email" if "username_or_email" in row else "username")


def _department(row):
    code = _get(row, "department_code", 32).upper()
    return _lookup(Department, "code", code, "department_code") if code else None


def _reserve(seen, field_name, value):
    if not value:
        return
    if isinstance(value, str) and connection.vendor == "mysql":
        with connection.cursor() as cursor:
            cursor.execute("SELECT HEX(WEIGHT_STRING(CONVERT(%s USING utf8mb4) COLLATE utf8mb4_0900_ai_ci))", [value])
            value = cursor.fetchone()[0]
    key = (field_name, value)
    if key in seen:
        raise RowError("DUPLICATE", field_name)
    seen[key] = None


def _matches(obj, values):
    return all(getattr(obj, key) == value for key, value in values.items())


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
    for key, value in values.items():
        setattr(obj, key, value)
    obj.save(update_fields=list(values))


def _save_values(model, existing, values):
    if existing:
        _update_values(existing, values)
        obj = existing
    else:
        obj = model.objects.create(**values)
    _verify_values(obj, values)
    return obj


def _structure(row, seen, update):
    code = _get(row, "department_code", 32, required=True).upper()
    slug = _get(row, "slug", 80, required=True).lower()
    try:
        validate_slug(slug)
        order = int(row.get("display_order") or 10)
        if not 0 <= order <= 32767:
            raise ValueError
    except ValidationError as exc:
        raise RowError("INVALID_FORMAT", "slug") from exc
    except ValueError as exc:
        raise RowError("INVALID_INTEGER", "display_order") from exc
    demo = _enum(row, "is_demo", ("0", "1", "TRUE", "FALSE", "YES", "NO"), "FALSE")
    _reserve(seen, "department_code", code)
    _reserve(seen, "slug", slug)
    existing = _lookup(Department, "code", code, "department_code", required=False)
    name = _get(row, "department_name", 120, required=True)
    description = _get(row, "short_description", 255)
    if (existing and existing.slug != slug) or Department.objects.filter(slug=slug).exclude(pk=getattr(existing, "pk", None)).exists():
        raise RowError("IDENTITY_CONFLICT", "slug")
    values = {"name": name}
    if description or not existing:
        values["short_description"] = description
    if not existing:
        values.update(code=code, slug=slug, is_demo=demo in {"1", "TRUE", "YES"}, display_order=order)
    cat_code = _get(row, "skill_category_code", 32).upper()
    cat_name = _get(row, "skill_category_name", 80)
    skill_code = _get(row, "skill_code", 40).upper()
    skill_name = _get(row, "skill_name", 80)
    if bool(cat_code) != bool(cat_name) or bool(skill_code) != bool(skill_name) or (skill_code and not cat_code):
        raise RowError("REQUIRED_PAIR", "skill_category_code")
    _reserve(seen, "skill_category_code", cat_code)
    _reserve(seen, "skill_code", skill_code)
    category = _lookup(SkillCategory, "code", cat_code, "skill_category_code", required=False) if cat_code else None
    skill = _lookup(Skill, "code", skill_code, "skill_code", required=False) if skill_code else None
    if (category and (category.department_id != getattr(existing, "pk", None) or category.name != cat_name)
            or skill and (skill.category_id != getattr(category, "pk", None) or skill.name != skill_name)):
        raise RowError("IDENTITY_CONFLICT", "skill_code")
    changed = existing and update and (not _matches(existing, values) or (cat_code and not category) or (skill_code and not skill))
    if existing and not changed:
        return Change("skipped")

    def apply():
        dept = _save_values(Department, existing, values)
        dest = category
        if cat_code and not dest:
            dest = _save_values(SkillCategory, None, {"code": cat_code, "name": cat_name, "department": dept})
        if skill_code and not skill:
            _save_values(Skill, None, {"code": skill_code, "name": skill_name, "category": dest})

    return Change("updated" if existing else "created", apply)


def _members(row, seen, update):
    username = _get(row, "username", 150, required=True)
    full_name = _get(row, "full_name", 120, required=True)
    try:
        User._meta.get_field("username").run_validators(username)
    except ValidationError as exc:
        raise RowError("INVALID_FORMAT", "username") from exc
    email = _get(row, "email", 254).lower()
    if email:
        try:
            validate_email(email)
        except ValidationError as exc:
            raise RowError("INVALID_FORMAT", "email") from exc
    phone = _get(row, "phone", 32)
    if phone and not is_valid_phone_number(phone):
        raise RowError("INVALID_FORMAT", "phone")
    mssv = _get(row, "mssv", 20)
    member_code = _get(row, "member_code", 24)
    _enum(row, "role", (Role.MEMBER,), Role.MEMBER)
    status = _enum(row, "membership_status", ClubMembershipStatus.values, ClubMembershipStatus.ACTIVE)
    affiliation = _enum(row, "affiliation", Affiliation.values, Affiliation.KMA)
    dept = _department(row)
    joined = row.get("joined_at")
    try:
        joined_at = date.fromisoformat(joined) if joined and re.fullmatch(r"\d{4}-\d{2}-\d{2}", joined) else None
        if joined and joined_at is None:
            raise ValueError
    except ValueError as exc:
        raise RowError("INVALID_ISO_DATE", "joined_at") from exc
    note = _get(row, "note", 255)
    existing = _lookup(User, "username", username, "username", required=False)
    if User.objects.filter(username__iexact=username).exclude(pk=getattr(existing, "pk", None)).exists():
        raise RowError("AMBIGUOUS_KEY", "username")
    _reserve(seen, "username", username.casefold())
    for header, key, value in (
        ("email", "email_canonical", canonical_email(email)), ("mssv", "mssv", mssv),
        ("phone", "normalized_phone", normalize_phone_number(phone)),
    ):
        _reserve(seen, header, value)
        if value and User.objects.filter(**{key: value}).exclude(pk=getattr(existing, "pk", None)).exists():
            raise RowError("IDENTITY_CONFLICT", header)
        if existing and value and getattr(existing, key) != value:
            raise RowError("IDENTITY_CONFLICT", header)
    _reserve(seen, "member_code", member_code.casefold())
    if member_code and ClubMembership.objects.filter(member_code=member_code).exclude(user_id=getattr(existing, "pk", None)).exists():
        raise RowError("IDENTITY_CONFLICT", "member_code")
    values = {"full_name": full_name}
    for name, length in (("display_name", 120), ("school", 120)):
        value = _get(row, name, length)
        if value:
            values[name] = value
    if existing:
        if member_code and not ClubMembership.objects.filter(user=existing, member_code=member_code).exists():
            raise RowError("IDENTITY_CONFLICT", "member_code")
        # Hồ sơ hiện hữu chỉ cho phép sửa trường trình bày; quyền và quan hệ Ban đi qua workflow nghiệp vụ.
        if not update or _matches(existing, values):
            return Change("skipped")
        expected = {
            "display_name": existing.display_name,
            "school": existing.school,
            **values,
        }
        return Change("updated", partial(_update_values, existing, values), partial(_verify_values, existing, expected))
    if not joined_at:
        raise RowError("REQUIRED", "joined_at")
    if dept and status != ClubMembershipStatus.ACTIVE:
        raise RowError("MEMBERSHIP_NOT_ACTIVE", "department_code")

    user_values = {
        "username": username,
        "email": email,
        "phone": phone,
        "mssv": mssv or None,
        "affiliation": affiliation,
        "role": Role.MEMBER,
        "account_status": AccountStatus.UNVERIFIED,
        "display_name": "",
        "school": "",
        **values,
    }
    expected_user = {
        **user_values,
        "normalized_phone": normalize_phone_number(phone),
        "normalized_email": email or None,
        "email_canonical": canonical_email(email),
        "email_verified_at": None,
        "phone_verified_at": None,
        "is_locked": False,
        "is_staff": False,
        "is_superuser": False,
    }
    written = []

    def apply():
        user = User(**user_values)
        user.set_unusable_password()
        user.save()
        written.append((user, expected_user))

        membership_values = {
            "user": user,
            "member_code": member_code or _generate_next_member_code(joined_at.year),
            "status": status,
            "joined_at": joined_at,
        }
        membership = ClubMembership.objects.create(**membership_values)
        written.append((membership, membership_values))
        if dept:
            department_values = {"user": user, "department": dept, "status": DeptMembershipStatus.ACTIVE, "joined_at": joined_at}
            department_membership = DepartmentMembership.objects.create(**department_values)
            written.append((department_membership, department_values))

        event_values = {
            "user": user, "event_type": LifecycleEventType.APPROVED_CLUB, "department": dept,
            "title": "Nhập hồ sơ thành viên KMG", "note": note, "actor": None, "metadata": {},
        }
        event = record_lifecycle_event(**event_values)
        written.append((event, {**event_values, "created_at": event.created_at}))

    def reconcile():
        for obj, expected in written:
            _verify_values(obj, expected)
        user = written[0][0]
        if user.has_usable_password():
            raise RowError("CONTENT_MISMATCH")

    return Change("created", apply, reconcile)


def _skills(row, seen, update):
    user = _target_user(row)
    code = _get(row, "skill_code", 40, required=True).upper()
    skill = _lookup(Skill, "code", code, "skill_code")
    _reserve(seen, "skill_code", (user.pk, skill.pk))
    proficiency = _enum(row, "proficiency", SkillProficiency.values, SkillProficiency.INTERMEDIATE)
    if row.get("verified_by"):
        raise RowError("REQUIRES_GOVERNANCE", "verified_by")
    try:
        existing = UserSkill.objects.get(user=user, skill=skill)
    except UserSkill.DoesNotExist:
        existing = None
    note = _get(row, "experience_note", 255) or _get(row, "evidence_note", 255)
    values = {"proficiency": proficiency}
    if note or not existing:
        values["experience_note"] = note
    if existing:
        if not update or _matches(existing, values):
            return Change("skipped")
        if existing.verification_status != SkillVerificationStatus.SELF_DECLARED:
            raise RowError("REQUIRES_GOVERNANCE", "proficiency")
    else:
        values.update(user=user, skill=skill, verification_status=SkillVerificationStatus.SELF_DECLARED)
    return Change("updated" if existing else "created", partial(_save_values, UserSkill, existing, values))


def _appointments(row, seen, actor):
    user = _target_user(row)
    code = _enum(row, "position_code", PositionCode.values)
    pos = _lookup(Position, "code", code, "position_code")
    dept = _department(row)
    term = _get(row, "term_label", 40, required=True)
    title = _get(row, "title_note", 120)
    ends = _parse_dt(row.get("ends_at"), field_name="ends_at")
    if (pos.scope_type == ScopeType.DEPARTMENT) != bool(dept) or pos.scope_type not in (ScopeType.CLUB, ScopeType.DEPARTMENT):
        raise RowError("SCOPE_MISMATCH", "department_code")
    if ends and ends <= timezone.now():
        raise RowError("INVALID_ISO_DATE", "ends_at")
    if not ClubMembership.objects.filter(user=user, status=ClubMembershipStatus.ACTIVE).exists():
        raise RowError("MEMBERSHIP_NOT_ACTIVE", "username_or_email")
    if dept and not DepartmentMembership.objects.filter(user=user, department=dept, status=DeptMembershipStatus.ACTIVE).exists():
        raise RowError("MEMBERSHIP_NOT_ACTIVE", "department_code")
    if code in (PositionCode.DEPUTY_HEAD, PositionCode.CORE_MEMBER):
        allowed = PermissionEngine.authorize(actor, "dept.deputy.appoint", department=dept, target_user=user)
        if not allowed and not PermissionEngine.authorize(actor, "club.officer.appoint_deputy", target_user=user):
            raise RowError("APPROVER_FORBIDDEN", "position_code")
    elif not PermissionEngine.authorize(actor, appointing_permission(code), target_user=user):
        raise RowError("APPROVER_FORBIDDEN", "position_code")
    _reserve(seen, "position_code", (user.pk, pos.pk, getattr(dept, "pk", None), term.casefold()))
    expected = {"user": user, "position": pos, "department": dept, "term_label": term, "title_note": title}
    if ends:  # để trống thì hệ thống đặt nhiệm kỳ mặc định 12 tháng
        expected["ends_at"] = ends
    matches = list(Appointment.objects.filter(user=user, position=pos, department=dept, term_label=term)[:2])
    if matches:
        if len(matches) != 1 or not _matches(matches[0], expected):
            raise RowError("IDENTITY_CONFLICT", "term_label")
        return Change("skipped")
    if pos.is_singleton:
        scope = f"{pos.scope_type}:{getattr(dept, 'pk', 0)}:0:{pos.code}"
        _reserve(seen, "position_code", scope)
        if Appointment.objects.filter(singleton_active_key=scope).exists():
            raise RowError("IDENTITY_CONFLICT", "position_code")

    def apply():
        result = appoint_officer(actor=actor, target_user=user, position=pos, department=dept,
                                 term_label=term, title_note=title, ends_at=ends)
        result.refresh_from_db()
        if not _matches(result, expected) or result.appointed_by_id != actor.pk:
            raise RowError("CONTENT_MISMATCH")

    return Change("created", apply)


def _history(row, seen):
    user = _target_user(row)
    allowed = set(LifecycleEventType.values) - {
        LifecycleEventType.APPROVED_CLUB, LifecycleEventType.APPOINTED, LifecycleEventType.ROLE_ENDED,
    }
    event_type = _enum(row, "event_type", allowed)
    dept = _department(row)
    title = _get(row, "title", 200, required=True)
    note = _get(row, "note", 255)
    when = _parse_dt(_get(row, "occurred_at", 40, required=True), field_name="occurred_at")
    iso = when.astimezone(utc_timezone.utc).isoformat()
    key = _digest([user.pk, event_type, getattr(dept, "pk", None), title, iso])
    _reserve(seen, "occurred_at", key)
    match = MemberLifecycleEvent.objects.filter(user=user, metadata__import_key=key)
    if match.exists():
        if match.count() != 1 or not match.filter(note=note).exists():
            raise RowError("IDENTITY_CONFLICT", "occurred_at")
        return Change("skipped")
    metadata = {"imported": True, "occurred_at": iso, "import_key": key}
    expected = {"user": user, "event_type": event_type, "department": dept, "title": title, "note": note, "metadata": metadata}

    def apply():
        result = record_lifecycle_event(**expected)
        result.refresh_from_db()
        if not _matches(result, expected):
            raise RowError("CONTENT_MISMATCH")

    return Change("created", apply)


def _target_identity():
    cfg = connection.settings_dict
    name = str(cfg["NAME"])
    if settings.SETTINGS_MODULE != "config.settings_test" or settings.KMG_ENV == "prod":
        raise RowError("TARGET_NOT_ISOLATED")
    if (
        connection.vendor == "mysql"
        and cfg.get("HOST") in ("127.0.0.1", "::1")
        and name == str(cfg.get("TEST", {}).get("NAME"))
        and re.fullmatch(r"test_[a-zA-Z0-9_]+", name)
    ):
        with connection.cursor() as cursor:
            cursor.execute("SELECT DATABASE(), VERSION(), @@server_uuid, @@FOREIGN_KEY_CHECKS")
            row = cursor.fetchone()
        if not row or len(row) != 4 or row[0] != name or not str(row[1]).startswith("8.4.") or not row[2] or row[3] != 1:
            raise RowError("TARGET_IDENTITY_UNVERIFIED")
        return _digest(["mysql", cfg["HOST"], cfg.get("PORT"), *row])
    if connection.vendor == "sqlite":
        path = Path(name).resolve()
        if (path.parent.parent == Path(tempfile.gettempdir()).resolve() and path.parent.name.startswith("kmg-tests-")
                and path.name in ("base.sqlite3", "test.sqlite3") and path.is_file()):
            with connection.cursor() as cursor:
                cursor.execute("PRAGMA database_list")
                databases = {db_name: file for _, db_name, file in cursor.fetchall()}
            if databases.get("main") and Path(databases["main"]).resolve() == path:
                return _digest(["sqlite", str(path)])
    raise RowError("TARGET_NOT_ISOLATED")


def _digest(value):
    return hashlib.sha256(json.dumps(value, cls=DjangoJSONEncoder, sort_keys=True, default=str).encode()).hexdigest()


def _manifest(content, suffix, kind, update, actor, *, lock):
    identity = _target_identity()
    schema = sorted(MigrationRecorder(connection).applied_migrations())
    tables = sorted(connection.introspection.table_names())
    if not schema:
        raise RowError("TARGET_SCHEMA_UNVERIFIED")
    if connection.vendor == "mysql":
        with connection.cursor() as cursor:
            cursor.execute("SELECT TABLE_NAME, ENGINE FROM information_schema.tables WHERE TABLE_SCHEMA = DATABASE()")
            engines = dict(cursor.fetchall())
        if any(engines.get(table) != "InnoDB" for table in tables):
            raise RowError("TARGET_SCHEMA_UNVERIFIED")
    state = hashlib.sha256()
    for model in STATE_MODELS:
        fields = [f.attname for f in model._meta.concrete_fields]
        rows = model.objects.order_by("pk").values_list(*fields)
        if lock:
            rows = rows.select_for_update()
        state.update(model._meta.label.encode())
        for row in rows.iterator():
            state.update(bytes.fromhex(_digest(row)))
    return {"source_sha256": hashlib.sha256(content).hexdigest(), "format": suffix,
            "schema_sha256": _digest([schema, tables]), "target_sha256": identity, "state_sha256": state.hexdigest(),
            "policy": "org-v3", "timezone": timezone.get_current_timezone_name(),
            "kind": kind, "update_existing": update, "actor": actor.pk if actor else None}


def _plan(kind, rows, report, update, actor):
    seen, plan = {}, []
    for row in rows:
        prior_count = len(seen)
        try:
            if row.numeric & TEXT_CELLS:
                raise RowError("TEXT_CELL_REQUIRED", sorted(row.numeric & TEXT_CELLS)[0])
            if kind == "appointments":
                change = _appointments(row.values, seen, actor)
            elif kind == "history":
                change = _history(row.values, seen)
            else:
                change = {"structure": _structure, "members": _members, "skills": _skills}[kind](row.values, seen, update)
            report.planned[change.outcome] += 1
            plan.append((row.number, change))
        except RowError as exc:
            while len(seen) > prior_count:
                seen.popitem()
            report.add_error(row.number, exc.code, exc.field_name)
    return plan


def run_org_import(*, kind, file_path, dry_run=True, update_existing=False, approve_by_username="",
                   approval_token="", actor=None):
    report = ImportReport(kind if kind in SUPPORTED_KINDS else "", dry_run)
    applied = 0
    current_row = 0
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
        path = Path(file_path)
        suffix = path.suffix.lower()
        content = _read_source(path)
        rows = _read_rows(content, suffix, kind)
        report.total_rows = len(rows)
        _target_identity()
        with transaction.atomic():
            report.manifest = _manifest(content, suffix, kind, update_existing, actor, lock=not dry_run)
            if not dry_run:
                try:
                    approved = signing.loads(approval_token, salt=APPROVAL_SALT, max_age=3600)
                except signing.BadSignature as exc:
                    raise RowError("INVALID_APPROVAL") from exc
                if approved != report.manifest:
                    raise RowError("STALE_APPROVAL")
            if kind == "appointments":
                lookup = User.objects.filter(pk=actor.pk, is_active=True, is_locked=False)
                try:
                    actor = lookup.get()
                except User.DoesNotExist as exc:
                    raise RowError("APPROVER_REQUIRED") from exc
            plan = _plan(kind, rows, report, update_existing, actor)
            if report.errors:
                return report
            if dry_run:
                report.approval_token = signing.dumps(report.manifest, salt=APPROVAL_SALT)
                return report
            for current_row, change in plan:
                if change.apply:
                    report.attempted += 1
                    change.apply()
                    applied += 1
            for current_row, change in plan:
                if change.reconcile:
                    change.reconcile()
        report.created = report.planned["created"]
        report.updated = report.planned["updated"]
        report.skipped = report.planned["skipped"]
        report.reconciled = applied
    except RowError as exc:
        report.add_error(exc.row or current_row, exc.code, exc.field_name)
        report.rolled_back = applied
    except (DatabaseError, ValidationError, PermissionDenied, GovernanceError):
        report.add_error(current_row, "IMPORT_REJECTED")
        report.rolled_back = applied
    return report
