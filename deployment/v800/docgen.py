"""Sinh tài liệu kỹ thuật V8 trực tiếp từ mã nguồn, để tài liệu không lệch với hệ thống đang chạy.

    python manage.py shell --settings=config.settings_test -c "from deployment.v800.docgen import main; main('docs/v800')"

Tạo từ điển dữ liệu, ERD và sơ đồ lớp (PlantUML), danh mục đường dẫn và ma trận quyền (xlsx, cần `openpyxl`).
Những phần cần diễn giải nghiệp vụ được viết tay ở cùng thư mục và không bị ghi đè.
"""
import ast
import csv
import inspect
import re
import textwrap
from functools import cached_property
from pathlib import Path

from django.apps import apps
from django.db import models
from django.urls import URLPattern, URLResolver, get_resolver

AREAS = [
    ("01-tai-khoan", "Tài khoản và phiên đăng nhập", ["accounts"]),
    ("02-to-chuc", "Tổ chức, chức vụ và quyền", ["organization"]),
    ("03-tuyen-thanh-vien", "Tuyển thành viên", ["recruitment"]),
    ("04-su-kien-va-ve", "Sự kiện, vé, thanh toán và phản hồi", ["events", "registrations", "feedback"]),
    ("05-cong-viec", "Công việc và sự kiện nội bộ", ["organizing", "operations"]),
    ("06-tai-chinh", "Tài chính", ["finance"]),
    ("07-tai-nguyen", "Tài liệu, đề xuất và đào tạo", ["programs"]),
    ("08-cong-dong", "Cộng đồng, nhắn tin và âm nhạc", ["social", "notifications", "pages", "public_portal"]),
    ("09-danh-gia", "Đánh giá và vinh danh", ["evaluations"]),
    ("10-kmg-ai", "KMG AI", ["aiassist"]),
    ("11-music-coach", "Dữ liệu nghiên cứu Music Coach", ["music_coach_data"]),
]
NOTE = "<!-- Tệp sinh tự động bởi deployment/v800/docgen.py. Sửa mã nguồn rồi chạy lại, không sửa tay. -->"
THEME = """!pragma layout smetana
skinparam shadowing false
skinparam defaultFontName Arial
skinparam roundCorner 6
skinparam class {
  BackgroundColor #FFFFFF
  BorderColor #3B4A6B
  HeaderBackgroundColor #E4E9F7
  ArrowColor #3B4A6B
}
hide circle
"""


def models_of(labels):
    return [m for label in labels for m in apps.get_app_config(label).get_models() if not m._meta.proxy]


def own_fields(model):
    return [f for f in model._meta.get_fields() if isinstance(f, models.Field) and not f.many_to_many]


def kind(field):
    if isinstance(field, models.ForeignKey | models.OneToOneField):
        return f"→ {field.related_model._meta.db_table}"
    name = type(field).__name__.removesuffix("Field")
    if isinstance(field, models.DecimalField):
        return f"{name}({field.max_digits},{field.decimal_places})"
    return f"{name}({field.max_length})" if field.max_length else name


def key(field):
    if field.primary_key:
        return "PK"
    marks = (["FK"] if field.is_relation else []) + (["UQ"] if field.unique else []) + (["IX"] if field.db_index and not field.is_relation else [])
    return ", ".join(marks)


def cell(text):
    return " ".join(str(text).split()).replace("|", "/")


# --- Từ điển dữ liệu ----------------------------------------------------------------------------------
def data_dictionary(out):
    total = sum(len(models_of(labels)) for _, _, labels in AREAS)
    lines = [NOTE, "", "# Từ điển dữ liệu", "",
             f"{total} bảng nghiệp vụ, chia theo {len(AREAS)} miền. Bảng của Django (phiên, quyền admin, lịch sử migration) không liệt kê. "
             "PK: khoá chính. FK: khoá ngoại. UQ: duy nhất. IX: có chỉ mục.", ""]
    for _, title, labels in AREAS:
        lines += [f"- [{title}](#{anchor(title)})"]
    for _, title, labels in AREAS:
        lines += ["", f"## {title}"]
        for model in models_of(labels):
            doc = inspect.cleandoc(model.__doc__ or "").split("\n\n")[0]
            doc = "" if doc.startswith(f"{model.__name__}(") else cell(doc)
            lines += ["", f"### {model._meta.db_table}", "", f"**{model._meta.verbose_name}** (`{model._meta.label}`). {doc}".strip(), "",
                      "| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |", "|---|---|---|---|---|"]
            for f in own_fields(model):
                choices = f" Giá trị: {', '.join(str(c[0]) for c in f.flatchoices)}." if f.choices and len(f.flatchoices) <= 14 else ""
                meaning = cell(f"{f.verbose_name}. {f.help_text}" if f.help_text else f.verbose_name)
                lines.append(f"| {f.column} | {kind(f)} | {key(f)} | {'có' if f.null or f.blank else 'không'} | {meaning}{cell(choices) and ' ' + cell(choices)} |")
            for f in model._meta.many_to_many:
                lines.append(f"| {f.name} | ↔ {f.related_model._meta.db_table} | FK | có | {cell(f.verbose_name)} (bảng nối {f.m2m_db_table()}) |")
            rules = [f"`{c.name}`" for c in model._meta.constraints] + [f"({', '.join(u)}) duy nhất" for u in model._meta.unique_together]
            if rules:
                lines += ["", "Ràng buộc: " + ", ".join(rules) + "."]
    write(out / "DATA_DICTIONARY.md", lines)
    return total


def anchor(title):
    return re.sub(r"[^\w-]", "", title.lower().replace(" ", "-"))


# --- ERD và sơ đồ lớp -----------------------------------------------------------------------------------
def erd(out):
    index = [NOTE, "", "# Sơ đồ thực thể liên kết", "",
             "Mỗi miền một sơ đồ. Khung xám là bảng ở miền khác. Nguồn PlantUML nằm ở `uml/erd-*.puml`.", ""]
    for slug, title, labels in AREAS:
        inside, lines, outside = models_of(labels), ["@startuml", THEME, f"title ERD · {title}"], set()
        for model in inside:
            lines.append(f'entity "{model._meta.db_table}" as {model._meta.db_table} {{')
            fields = own_fields(model)
            shown = [f for f in fields if f.primary_key or f.is_relation] + [f for f in fields if not f.primary_key and not f.is_relation][:7]
            for f in shown:
                lines.append(f"  {'*' if not f.null else ' '} {f.column} : {kind(f)}{' <<' + key(f) + '>>' if key(f) else ''}")
                if f.primary_key:
                    lines.append("  --")
            hidden = len(fields) - len(shown)
            lines += [f"  .. còn {hidden} cột .."] if hidden else []
            lines.append("}")
        for model in inside:
            for f in own_fields(model) + list(model._meta.many_to_many):
                if not f.is_relation or not f.related_model:
                    continue
                target = f.related_model
                if target not in inside:
                    outside.add(target)
                    if target._meta.label == "accounts.User" and len(inside) > 6:
                        continue        # Gần như bảng nào cũng trỏ tới tài khoản; vẽ hết thì không đọc được.
                left = "}o--o{" if f.many_to_many else ("|o" if f.one_to_one else "}o") + "--" + ("o|" if f.null else "||")
                lines.append(f"{model._meta.db_table} {left} {target._meta.db_table} : {f.name}")
        drawn = "\n".join(lines)
        for target in sorted(outside, key=lambda m: m._meta.db_table):
            if re.search(rf"-[o|{{]+ {target._meta.db_table} :", drawn):
                lines.insert(3, f'entity "{target._meta.db_table}" as {target._meta.db_table} #EEEEEE')
        if not re.search(r"-[o|{]+ accounts_user :", drawn) and any(m._meta.label == "accounts.User" for m in outside):
            lines.append('note "Các cột trỏ tới accounts_user\\nkhông vẽ để sơ đồ dễ đọc." as N1')
        write(out / "uml" / f"erd-{slug}.puml", [*lines, "@enduml"])
        index += [f"## {title}", "", f"![ERD {title}](uml/svg/erd-{slug}.svg)", ""]
    write(out / "DATABASE_ERD.md", index)


CLASS_AREAS = [
    ("to-chuc", "Tổ chức và quyền", ["accounts.User", "organization.ClubMembership", "organization.Department", "organization.DepartmentMembership",
                                     "organization.Position", "organization.Appointment", "organization.PermissionGrant",
                                     "organization.DepartmentTransferRequest"]),
    ("su-kien-ve", "Sự kiện và vé", ["events.Event", "events.TicketType", "events.EventStaff", "registrations.Ticket", "registrations.WaitlistEntry",
                                     "registrations.TicketTransfer", "registrations.PaymentRecord", "registrations.RefundRequest"]),
    ("cong-viec", "Công việc", ["organizing.Task", "operations.ClubTask", "operations.ClubTaskAssignee", "operations.TaskSubmission",
                                "operations.TaskReview", "operations.TaskExtensionRequest", "operations.ClubEventProfile",
                                "operations.EventAttendance"]),
    ("tai-chinh", "Tài chính", ["finance.FundCategory", "finance.FinancialTransaction", "finance.MemberContribution", "finance.FundPeriod", "finance.FundDue"]),
]


def class_diagrams(out):
    index = [NOTE, "", "# Sơ đồ lớp", "", "Bốn cụm lớp cốt lõi, kèm các phương thức nghiệp vụ do chính lớp đó định nghĩa.", ""]
    for slug, title, labels in CLASS_AREAS:
        chosen = [apps.get_model(label) for label in labels if label.split(".")[1].lower() in apps.get_app_config(label.split(".")[0]).models]
        lines = ["@startuml", THEME, f"title Sơ đồ lớp · {title}"]
        for model in chosen:
            lines.append(f"class {model.__name__} {{")
            lines += [f"  {f.name} : {type(f).__name__.removesuffix('Field')}" for f in own_fields(model) if not f.is_relation and not f.primary_key][:9]
            methods = [n for n, v in vars(model).items() if not n.startswith("_") and (inspect.isfunction(v) or isinstance(v, property | cached_property))
                       and getattr(getattr(v, "fget", None) or getattr(v, "func", None) or v, "__module__", "") == model.__module__
                       and n not in {"save", "clean", "get_absolute_url"}]
            if methods:
                lines += ["  --"] + [f"  {n}{'()' if inspect.isfunction(vars(model)[n]) else ''}" for n in methods[:10]]
            lines.append("}")
        for model in chosen:
            for f in own_fields(model) + list(model._meta.many_to_many):
                if f.is_relation and f.related_model in chosen:
                    many = '"*" -- "*"' if f.many_to_many else f'"0..1" -- "{"0..1" if f.null else "1"}"' if f.one_to_one else f'"*" --> "{"0..1" if f.null else "1"}"'
                    lines.append(f"{model.__name__} {many} {f.related_model.__name__} : {f.name}")
        write(out / "uml" / f"class-{slug}.puml", [*lines, "@enduml"])
        index += [f"## {title}", "", f"![Sơ đồ lớp {title}](uml/svg/class-{slug}.svg)", ""]
    write(out / "CLASS_DIAGRAMS.md", index)


# --- Danh mục đường dẫn -----------------------------------------------------------------------------------
GUARDS = {"login_required": "đã đăng nhập", "member_required": "thành viên CLB", "staff_required": "BTC", "lead_required": "Ban điều hành",
          "admin_required": "quản trị viên", "club_member_required": "thành viên đang sinh hoạt", "require_POST": "", "require_GET": "",
          "api_login_required": "đã đăng nhập (API)", "department_manager_required": "Chủ nhiệm hoặc quản trị viên",
          "event_duty_required": "phụ trách sự kiện"}


def decorators(view):
    """Tên các bộ kiểm tra đặt trên hàm xử lý, đọc từ mã nguồn."""
    view = inspect.unwrap(view)
    try:
        tree = ast.parse(textwrap.dedent(inspect.getsource(view)))
    except (OSError, TypeError, SyntaxError):
        return [], ""
    node = tree.body[0]
    names = [ast.unparse(d) for d in getattr(node, "decorator_list", [])]
    return names, (ast.get_docstring(node) or "").strip().split("\n")[0]


def patterns(resolver, prefix=""):
    for p in resolver.url_patterns:
        path = prefix + str(p.pattern)
        if isinstance(p, URLResolver):
            if p.app_name != "admin":
                yield from patterns(p, path)
        elif isinstance(p, URLPattern):
            yield path, p


def api_catalog(out):
    groups = {}
    for path, p in patterns(get_resolver()):
        module = inspect.unwrap(p.callback).__module__
        if module.startswith("django."):
            continue
        names, doc = decorators(p.callback)
        joined = " ".join(names)
        methods = "POST" if "require_POST" in joined else "GET" if "require_GET" in joined or "require_safe" in joined else "GET, POST"
        if found := re.search(r"require_http_methods\(\[(.*?)\]", joined):
            methods = found[1].replace("'", "")
        guard = [GUARDS.get(n.split("(")[0], "") for n in names]
        path = re.sub(r"[\^$]", "", path)
        groups.setdefault(module.split(".")[0], []).append((f"/{path}", methods, ", ".join(filter(None, guard)) or "kiểm tra trong hàm hoặc công khai",
                                                            p.callback.__name__, doc))
    count = sum(map(len, groups.values()))
    lines = [NOTE, "", "# Danh mục đường dẫn", "",
             f"{count} đường dẫn. Trang quản trị dữ liệu `/admin/` của Django không liệt kê. Cột Quyền là bộ kiểm tra đặt trước hàm xử lý; "
             "nhiều hàm còn kiểm tra thêm theo Ban, sự kiện hoặc bản ghi. Kết quả thử thật theo 21 vai trò nằm trong `PERMISSION_MATRIX.xlsx`.", ""]
    for app in sorted(groups):
        lines += [f"## {app}", "", "| Đường dẫn | Phương thức | Quyền | Hàm | Mô tả |", "|---|---|---|---|---|"]
        lines += [f"| `{path}` | {m} | {g} | {f} | {cell(d)} |" for path, m, g, f, d in groups[app]] + [""]
    write(out / "API_CATALOG.md", lines)
    return count


# --- Ma trận quyền ------------------------------------------------------------------------------------------
def permission_matrix(out):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    from organization import permissions as rules
    from organization.models import GrantBundleCode

    book = Workbook()
    head, bold = PatternFill("solid", fgColor="E4E9F7"), Font(bold=True)
    colours = {"OK": "D9F2DF", "LÀM ĐƯỢC": "D9F2DF", "Có": "D9F2DF", "403": "FBE0E0", "404": "F3F3F3", "LOGIN": "F3F3F3"}

    def sheet(title, header, rows, widths, note):
        ws = book.create_sheet(title)
        ws.append([note])
        ws.append(header)
        for row in rows:
            ws.append(row)
        for c in ws[2]:
            c.font, c.fill, c.alignment = bold, head, Alignment(wrap_text=True, vertical="center")
        for row in ws.iter_rows(min_row=3):
            for c in row:
                c.alignment = Alignment(vertical="top", wrap_text=c.column <= 2)
                if colour := colours.get(str(c.value)):
                    c.fill = PatternFill("solid", fgColor=colour)
        for i in range(1, len(header) + 1):
            ws.column_dimensions[get_column_letter(i)].width = widths[min(i - 1, len(widths) - 1)]
        ws.freeze_panes = "C3"

    offices = {"Trưởng ban (Ban mình)": rules.DEPT_HEAD_OWN_DEPT_PERMISSIONS, "Phó ban (mặc định)": rules.DEPUTY_HEAD_BASELINE_PERMISSIONS,
               "Phó chủ nhiệm (mặc định)": rules.VICE_CHAIRMAN_BASELINE_PERMISSIONS}
    bundles = {str(GrantBundleCode(code).label): codes for code, codes in
               {**rules.DEPUTY_HEAD_BUNDLE_PERMISSIONS, **rules.VICE_CHAIRMAN_PORTFOLIO_PERMISSIONS}.items() if code in GrantBundleCode.values}
    columns = {**offices, **bundles}
    sheet("Mã quyền", ["Mã quyền", "Ý nghĩa", "Phạm vi", "Có ghi dữ liệu", *columns],
          [[code, name, str(scope.label if hasattr(scope, "label") else scope), "Có" if writes else "", *("Có" if code in codes else "" for codes in columns.values())]
           for code, name, _, scope, writes in rules.PERMISSIONS_CATALOG], [34, 52, 14, 14, 18],
          "Danh mục mã quyền và quyền đi kèm từng chức vụ, gói. Chủ nhiệm có quyền nghiệp vụ toàn CLB; tài liệu mật vẫn cần được cấp riêng.")
    folder = Path(rules.__file__).parent / "datasets"
    for title, file, note in (
            ("Mở trang", "actor_routes.csv", "Mỗi ô là kết quả 21 vai trò mở thẳng địa chỉ. Bài kiểm thử organization/test_v8_actor_matrix.py so từng ô."),
            ("Thao tác ghi", "actor_actions.csv", "Mỗi ô là kết quả thử thao tác thật, so dữ liệu trước và sau. LÀM ĐƯỢC: dữ liệu đã đổi.")):
        with open(folder / file, encoding="utf-8-sig", newline="") as handle:
            header, *rows = csv.reader(handle)
        sheet(title, header, rows, [44, 16], note)
    del book["Sheet"]
    book.save(out / "PERMISSION_MATRIX.xlsx")


def write(path, lines):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8", newline="\n")


def main(folder):
    out = Path(folder)
    tables = data_dictionary(out)
    erd(out)
    class_diagrams(out)
    routes = api_catalog(out)
    permission_matrix(out)
    print(f"{tables} bảng, {routes} đường dẫn")
