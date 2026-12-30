"""Diễn tập nâng cấp dữ liệu từ bản trước lên V8, chỉ trên MySQL của bản diễn tập và dữ liệu mẫu.

Mã của bản trước dựng cơ sở dữ liệu, V8 chạy migration, rồi so từng dòng của mọi cột cũ. Không kết nối dữ liệu thật.

    set KMG_V800_REHEARSAL=1
    python -B -m deployment.v800.upgrade_rehearsal --old D:/clubevent/kmg-v7369 --out ket-qua
"""
import argparse
import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import demo, runtime as rt

NEW_ROWS = {"django_migrations", "django_content_type", "auth_permission"}


def environment(schema, folder: Path) -> dict:
    private = rt.read("private.json")
    keep = {k: v for k, v in os.environ.items() if not k.startswith(("KMG_", "DB_", "DATABASE_", "AI_", "GEMINI", "SEPAY"))}
    return {
        **keep, "KMG_ENV_FILE": "", "KMG_ENV": "dev", "DEBUG": "1", "ALLOW_DEMO_SEED": "1",
        "DJANGO_SETTINGS_MODULE": "config.settings", "DATABASE_URL": "", "DB_ENGINE": "mysql", "DB_HOST": "127.0.0.1",
        "DB_PORT": str(rt.MYSQL), "DB_NAME": schema, "DB_USER": "root", "DB_PASSWORD": private["root"],
        "SECRET_KEY": private["secret"], "CERT_SIGNING_KEY": private["cert"], "CHAT_MASTER_KEK": private["chat"],
        "CACHE_URL": "locmem://", "MEDIA_ROOT": str(folder / "media"), "PRIVATE_VAULT_ROOT": str(folder / "vault"),
        "LOG_ROOT": str(folder / "logs"), "AI_PROVIDER": "mock", "AI_API_KEY": "", "AI_ALLOW_EXTERNAL_PROVIDERS": "0",
        "SMS_PROVIDER": "console", "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1",
    }


def manage(root, env, *args) -> str:
    done = subprocess.run([sys.executable, "-B", "manage.py", *args], cwd=root, env=env, stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode:
        raise SystemExit(f"[LỖI] {' '.join(args)}\n{done.stdout[-1500:]}\n{done.stderr[-3000:]}")
    return done.stdout.strip()


def snapshot(schema, columns=None) -> dict:
    """{bảng: {khoá chính: [giá trị các cột]}}. `columns` giới hạn về các cột của bản trước."""
    result = {}
    with demo.database(schema) as connection, connection.cursor() as cursor:
        cursor.execute("SELECT table_name, column_name, column_key FROM information_schema.columns "
                       "WHERE table_schema=%s ORDER BY table_name, ordinal_position", [schema])
        layout = {}
        for table, column, key in cursor.fetchall():
            layout.setdefault(table, []).append((column, key == "PRI"))
        for table, found in layout.items():
            names = columns[table] if columns and table in columns else [name for name, _ in found]
            missing = set(names) - {name for name, _ in found}
            if missing:
                raise SystemExit(f"[LỖI] {table} mất cột {sorted(missing)}")
            keys = [i for i, name in enumerate(names) if (name, True) in found]
            cursor.execute(f"SELECT {', '.join(f'`{name}`' for name in names)} FROM `{table}`")
            result[table] = {"columns": names, "rows": {tuple(row[i] for i in keys): row for row in cursor.fetchall()}}
    return result


def orphans(schema) -> tuple[int, list]:
    with demo.database(schema) as connection, connection.cursor() as cursor:
        cursor.execute("SELECT table_name, column_name, referenced_table_name, referenced_column_name FROM "
                       "information_schema.key_column_usage WHERE table_schema=%s AND referenced_table_name IS NOT NULL", [schema])
        links, broken = cursor.fetchall(), []
        for table, column, parent, key in links:
            cursor.execute(f"SELECT COUNT(*) FROM `{table}` c LEFT JOIN `{parent}` p ON c.`{column}`=p.`{key}` "
                           f"WHERE c.`{column}` IS NOT NULL AND p.`{key}` IS NULL")
            if count := cursor.fetchone()[0]:
                broken.append([table, column, count])
    return len(links), broken


CHECK = r'''
import json
from collections import Counter
from django.test import Client
from django.test.utils import override_settings
from accounts.models import Role, User
from organization.models import ClubMembership, Department, DepartmentMembership
from organizing.models import Department as Old
twice = lambda values: sorted(str(k) for k, n in Counter(values).items() if n > 1)
active = DepartmentMembership.objects.filter(status="ACTIVE")
facts = {
 "email trung": len(twice(e.lower() for e in User.objects.exclude(email="").values_list("email", flat=True))),
 "tu cach CLB trung": len(twice(ClubMembership.objects.values_list("user_id", flat=True))),
 "ho so Ban dang hoat dong trung": len(twice(active.values_list("user_id", "department_id"))),
 "nguoi trong Ban ma thieu Ban chinh": ClubMembership.objects.filter(user__in=active.values("user"), primary_department=None).count(),
 "Ban cu chua noi Ban chinh thuc": list(Old.objects.filter(canonical=None).values_list("name", flat=True)),
 "Ban chinh thuc": Department.objects.count(),
}
pages, failures = 0, []
paths = ["/", "/dashboard/", "/events/", "/tickets/", "/notifications/", "/accounts/profile/", "/organization/", "/tasks/"]
with override_settings(ALLOWED_HOSTS=["testserver"], SECURE_SSL_REDIRECT=False):
    for role in Role.values:
        user = User.objects.filter(role=role, is_active=True).first()
        if not user: continue
        client = Client(raise_request_exception=False); client.force_login(user)
        for path in paths:
            code = client.get(path, follow=True).status_code; pages += 1
            if code >= 500: failures.append([role, path, code])
facts["trang da mo"], facts["trang loi may chu"] = pages, failures
print("FACTS" + json.dumps(facts, ensure_ascii=False))
'''


def rehearse(old: Path, label: str, seeds: list) -> dict:
    schema, folder = f"kmg_nangcap_{secrets.token_hex(4)}", Path(tempfile.mkdtemp(prefix="kmg-nangcap-"))
    env, report, clock = environment(schema, folder), {"bo du lieu": label}, time.monotonic()
    (folder / "logs").mkdir()
    with demo.database() as connection, connection.cursor() as cursor:
        cursor.execute(f"CREATE DATABASE `{schema}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
    try:
        manage(old, env, "migrate", "--no-input")
        for seed in seeds:
            manage(old, env, *seed)
        before = snapshot(schema)
        links, broken = orphans(schema)
        report["truoc"] = {"bang": len(before), "dong": sum(len(t["rows"]) for t in before.values()), "khoa ngoai": links, "mo coi": broken}
        dump = folder / "truoc.sql"
        with dump.open("wb") as out:
            demo.mysql_tool("mysqldump", schema, stdout=out)

        started = time.monotonic()
        report["migration"] = [line.strip() for line in manage(rt.ROOT, env, "migrate", "--no-input").splitlines() if "Applying" in line]
        report["giay migration"] = round(time.monotonic() - started, 1)
        manage(rt.ROOT, env, "migrate", "--check")
        after = snapshot(schema, {table: found["columns"] for table, found in before.items()})
        links, broken = orphans(schema)
        report["sau"] = {"bang": len(after), "dong": sum(len(t["rows"]) for t in after.values()), "khoa ngoai": links, "mo coi": broken}
        report["bang moi"] = sorted(set(after) - set(before))
        report["bang mat"] = sorted(set(before) - set(after))
        report["dong mat"], report["dong them"], report["o thay doi"] = {}, {}, {}
        for table, found in before.items():
            rows, now = found["rows"], after.get(table, {"rows": {}})["rows"]
            if gone := len(rows.keys() - now.keys()):
                report["dong mat"][table] = gone
            if (more := len(now.keys() - rows.keys())) and table not in NEW_ROWS:
                report["dong them"][table] = more
            for key in rows.keys() & now.keys():
                for name, a, b in zip(found["columns"], rows[key], now[key]):
                    if a != b:
                        change = report["o thay doi"].setdefault(f"{table}.{name}", 0)
                        report["o thay doi"][f"{table}.{name}"] = change + 1
        report["nghiep vu"] = json.loads(manage(rt.ROOT, env, "shell", "-c", CHECK).split("FACTS", 1)[1])

        # Quay lại: nạp bản sao lưu trước nâng cấp, so lại từng ô, rồi để mã cũ xác nhận lược đồ.
        with demo.database() as connection, connection.cursor() as cursor:
            cursor.execute(f"DROP DATABASE `{schema}`")
            cursor.execute(f"CREATE DATABASE `{schema}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        with dump.open("rb") as source:
            demo.mysql_tool("mysql", schema, stdin=source)
        manage(old, env, "migrate", "--check")
        report["quay lai giong het"] = snapshot(schema) == before
    finally:
        with demo.database() as connection, connection.cursor() as cursor:
            cursor.execute(f"DROP DATABASE IF EXISTS `{schema}`")
        shutil.rmtree(folder, ignore_errors=True)
    facts = report["nghiep vu"]
    report["dat"] = not any((report["bang mat"], report["dong mat"], report["sau"]["mo coi"], facts["trang loi may chu"],
                             facts["email trung"], facts["tu cach CLB trung"], facts["ho so Ban dang hoat dong trung"],
                             facts["nguoi trong Ban ma thieu Ban chinh"])) and report["quay lai giong het"]
    report["giay"] = round(time.monotonic() - clock, 1)
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--old", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--only", choices=("demo", "staging"))
    options = parser.parse_args()
    if not rt.REHEARSAL:
        raise SystemExit("Chỉ chạy trên bản diễn tập: đặt KMG_V800_REHEARSAL=1")
    sets = {"demo": [["seed_demo"]], "staging": [["seed_staging", "--scale", "smoke"]]}
    chosen = {name: seeds for name, seeds in sets.items() if options.only in (None, name)}
    with ThreadPoolExecutor() as pool:
        reports = list(pool.map(lambda item: rehearse(options.old.resolve(), *item), chosen.items()))
    options.out.mkdir(parents=True, exist_ok=True)
    (options.out / "NANG_CAP.json").write_text(json.dumps(reports, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(reports, ensure_ascii=False, indent=1))
    raise SystemExit(0 if all(r["dat"] for r in reports) else 1)


if __name__ == "__main__":
    main()
