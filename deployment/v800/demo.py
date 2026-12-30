"""Vận hành bản trình diễn V8 trên Windows. Dùng các tệp .bat trong thư mục `trinh-dien`."""
import argparse
import hashlib
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zipfile
from contextlib import contextmanager
from datetime import datetime, timedelta
from email import message_from_bytes, policy
from functools import partial
from pathlib import Path

from . import runtime as rt

HOME, ROOT = rt.HOME, rt.ROOT
MYSQL_BIN = Path(os.environ.get("ProgramFiles", "")) / "MySQL/MySQL Server 8.4/bin"
# Mô hình tìm bàn tay của MediaPipe, có sẵn trên máy. Thiếu tệp này thì Music Coach dùng cách tự chỉ đầu ngón.
HAND_MODEL = rt.BASE / "tools/hand_landmarker.task"
REDIS_EXE = rt.BASE / "tools/redis/redis-server.exe"
CHROME = Path(os.environ.get("ProgramFiles", "")) / "Google/Chrome/Application/chrome.exe"
SAFE_DEMO = "https://kmg.vudz.workers.dev/"
HIDDEN = getattr(subprocess, "CREATE_NO_WINDOW", 0)
WEB_ARGS = ["-B", "-m", "deployment.v800.server"]
SCHEDULER_ARGS = ["-B", "-m", "deployment.scheduler"]
TITLE = "Hồ sơ CLB" if rt.CLUB else "Bản trình diễn V8"
ACCOUNTS = HOME / ("TAI_KHOAN_QUAN_TRI.txt" if rt.CLUB else "TAI_KHOAN_TRINH_DIEN.txt")
ROSTER = HOME / "danh-sach-thanh-vien.csv"
# Tên thật cho bản trình diễn trên máy. Lập lần đầu từ danh sách của hồ sơ CLB, sau đó chủ dự án sửa trực tiếp tệp này.
NAMES = HOME / "ten-nguoi-that.csv"
CLUB_ROSTER = rt.BASE / rt.PROFILES["CLUB"][0] / "danh-sach-thanh-vien.csv"


class Stop(SystemExit):
    """Dừng với một câu người vận hành hiểu được."""


def say(text):
    print(text, flush=True)


# --- Tiến trình ---------------------------------------------------------------------------------------
def port_open(port) -> bool:
    with socket.socket() as sock:
        sock.settimeout(0.5)
        return sock.connect_ex(("127.0.0.1", port)) == 0


def spawn(name, args, *, cwd=ROOT, env=None, port=None):
    with (HOME / "logs" / f"{name}.log").open("ab") as log:
        launch = partial(subprocess.Popen, [str(a) for a in args], cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=log)
        try:  # Tách khỏi cửa sổ đã gọi, để đóng cửa sổ đó không kéo theo máy chủ.
            process = launch(creationflags=HIDDEN | getattr(subprocess, "CREATE_BREAKAWAY_FROM_JOB", 0))
        except OSError:
            process = launch(creationflags=HIDDEN)
    pids = rt.read("pids.json") if (HOME / "pids.json").exists() else {}
    rt.write("pids.json", {**pids, name: process.pid})
    for _ in range(240 if port else 0):
        if port_open(port):
            return
        if process.poll() is not None:
            break
        time.sleep(0.25)
    if port:
        raise Stop(f"[LỖI] {name} không khởi động được. Xem {HOME / 'logs' / (name + '.log')}")


def command_line(pid) -> str:
    query = f'(Get-CimInstance Win32_Process -Filter "ProcessId={int(pid)}").CommandLine'
    return subprocess.run(["powershell", "-NoProfile", "-Command", query], capture_output=True, text=True,
                          creationflags=HIDDEN).stdout.strip()


def running(pid) -> bool:
    listing = subprocess.run(["tasklist", "/FI", f"PID eq {int(pid)}", "/NH", "/FO", "CSV"], capture_output=True, text=True,
                             errors="replace", creationflags=HIDDEN).stdout
    return f'"{int(pid)}"' in listing


def stop_process(name, *needles):
    """Chỉ dừng đúng tiến trình bản này đã mở: khớp cả PID đã ghi lẫn dòng lệnh."""
    pids = rt.read("pids.json") if (HOME / "pids.json").exists() else {}
    pid = pids.pop(name, None)
    if pid and all(n in command_line(pid) for n in needles):
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True, creationflags=HIDDEN)
    rt.write("pids.json", pids)


# --- MySQL, Redis -------------------------------------------------------------------------------------
def database(schema=None):
    """Kết nối quản trị, sau khi chắc chắn đây là MySQL riêng của bản trình diễn."""
    import pymysql

    connection = pymysql.connect(host="127.0.0.1", port=rt.MYSQL, user="root", password=rt.read("private.json")["root"],
                                 database=schema, autocommit=True, connect_timeout=5, charset="utf8mb4")
    with connection.cursor() as cursor:
        cursor.execute("SELECT @@port, @@datadir")
        port, folder = cursor.fetchone()
    if port != rt.MYSQL or Path(folder).resolve() != (HOME / "mysql").resolve():
        connection.close()
        raise Stop("[LỖI] Cổng MySQL đang do một máy chủ khác sử dụng. Không thao tác gì thêm.")
    return connection


def cache():
    import redis

    client = redis.Redis(host="127.0.0.1", port=rt.REDIS, db=1, password=rt.read("private.json")["cache"], socket_timeout=4)
    if client.info("server")["tcp_port"] != rt.REDIS:
        raise Stop("[LỖI] Cổng Redis đang do một máy chủ khác sử dụng.")
    return client


def start_services():
    if not port_open(rt.MYSQL):
        args = [MYSQL_BIN / "mysqld.exe", "--no-defaults", f"--datadir={HOME / 'mysql'}", f"--port={rt.MYSQL}",
                "--bind-address=127.0.0.1", "--mysqlx=0", "--skip-log-bin", "--local-infile=0", "--secure-file-priv=NULL",
                "--innodb-buffer-pool-size=192M", "--innodb-flush-log-at-trx-commit=2"]
        bootstrap = HOME / "bootstrap.sql"
        if bootstrap.exists():
            args.append(f"--init-file={bootstrap}")
        spawn("mysql", args, cwd=HOME, port=rt.MYSQL)
        for attempt in range(40):
            try:
                database().close()
                break
            except Exception:
                if attempt == 39:
                    raise
                time.sleep(0.25)
        bootstrap.unlink(missing_ok=True)
    database().close()
    if not port_open(rt.REDIS):
        spawn("redis", [REDIS_EXE, "redis.conf"], cwd=HOME, port=rt.REDIS)
    cache().ping()


def mysql_tool(tool, schema, **streams):
    options = ["--single-transaction", "--set-gtid-purged=OFF", "--no-tablespaces", "--hex-blob"] if tool == "mysqldump" else []
    subprocess.run([MYSQL_BIN / f"{tool}.exe", "--no-defaults", "--host=127.0.0.1", f"--port={rt.MYSQL}", "--protocol=TCP",
                    "--user=root", "--default-character-set=utf8mb4", *options, schema], check=True,
                   env={**os.environ, "MYSQL_PWD": rt.read("private.json")["root"]}, **streams)


def row_counts(schema) -> dict:
    with database(schema) as connection, connection.cursor() as cursor:
        cursor.execute("SHOW FULL TABLES WHERE Table_type = 'BASE TABLE'")
        tables = [row[0] for row in cursor.fetchall()]
        counts = {}
        for table in tables:
            cursor.execute(f"SELECT COUNT(*) FROM `{table}`")
            counts[table] = cursor.fetchone()[0]
    return counts


# --- Cài đặt, dữ liệu ---------------------------------------------------------------------------------
def install():
    """Lần đầu: tạo thư mục riêng, bí mật ngẫu nhiên, MySQL và Redis riêng."""
    missing = [str(p) for p in (MYSQL_BIN / "mysqld.exe", REDIS_EXE) if not p.exists()]
    if missing:
        raise Stop("[LỖI] Thiếu chương trình: " + ", ".join(missing))
    busy = [str(p) for p in (rt.WEB, rt.MYSQL, rt.REDIS) if port_open(p)]
    if busy:
        raise Stop("[LỖI] Cổng đang được chương trình khác dùng: " + ", ".join(busy))
    if (HOME / "mysql").exists():
        raise Stop(f"[LỖI] {HOME} có dữ liệu nhưng thiếu cấu hình. Hãy đổi tên thư mục đó rồi chạy lại.")
    say("Cài đặt lần đầu, mất khoảng một đến hai phút...")
    (HOME / "logs").mkdir(parents=True, exist_ok=True)
    user = subprocess.check_output(["whoami"], text=True).strip()
    subprocess.run(["icacls", str(HOME), "/inheritance:r", "/grant:r", f"{user}:(OI)(CI)F", "*S-1-5-18:(OI)(CI)F"],
                   check=True, capture_output=True)
    keys = {name: secrets.token_hex(32) for name in ("root", "cache", "secret", "cert", "chat")}
    (HOME / "redis.conf").write_text(
        f'bind 127.0.0.1\nport {rt.REDIS}\nprotected-mode yes\nrequirepass {keys["cache"]}\nsave ""\nappendonly no\n', encoding="ascii")
    subprocess.run([MYSQL_BIN / "mysqld.exe", "--no-defaults", "--initialize-insecure", f"--datadir={HOME / 'mysql'}"],
                   check=True, capture_output=True)
    (HOME / "bootstrap.sql").write_text(f"ALTER USER 'root'@'localhost' IDENTIFIED BY '{keys['root']}';\n", encoding="ascii")
    rt.write("private.json", keys)


def new_generation() -> dict:
    """Một cơ sở dữ liệu và thư mục tệp mới, chưa đưa vào sử dụng."""
    token = secrets.token_hex(6)
    data = {"marker": rt.MARKER, "schema": f"kmg_v800_{token}", "storage": f"data-{token}", "password": secrets.token_hex(32),
            "created": datetime.now().isoformat(timespec="seconds")}
    for name in ("media", "vault", "mail"):
        (HOME / data["storage"] / name).mkdir(parents=True)
    with database() as connection, connection.cursor() as cursor:
        cursor.execute(f"CREATE DATABASE {data['schema']} CHARACTER SET utf8mb4")
        cursor.execute(f"CREATE USER '{data['schema']}'@'localhost' IDENTIFIED BY '{data['password']}'")
        cursor.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON {data['schema']}.* TO '{data['schema']}'@'localhost'")
    return data


def django_env(data, *, admin=False) -> dict:
    return {**os.environ, **rt.environment(data, admin=admin), "KMG_V800_STORAGE": data["storage"]}


def manage(data, *args, admin=False):
    result = subprocess.run([sys.executable, "-B", "manage.py", *args], cwd=ROOT, env=django_env(data, admin=admin),
                            capture_output=True, text=True, encoding="utf-8")
    if result.returncode:
        (HOME / "logs/setup.log").write_text(result.stdout + result.stderr, encoding="utf-8")
        raise Stop(f"[LỖI] Bước {args[0]} thất bại. Xem {HOME / 'logs/setup.log'}")
    return result.stdout


def showcase_names() -> dict:
    """Tên người trong bản trình diễn: diễn tập dùng tên hư cấu, bản Internet không bao giờ nhận danh sách thành viên."""
    if rt.REHEARSAL:
        return {}
    if rt.ONLINE or not (NAMES.exists() or CLUB_ROSTER.exists()):
        return {"real_names": True}
    return {"names_file": str(NAMES), "roster": str(CLUB_ROSTER)}


def build_showcase() -> dict:
    data = new_generation()
    say("Tạo bảng dữ liệu...")
    manage(data, "migrate", "--no-input", admin=True)
    say("Dựng dữ liệu trình diễn...")
    # Lệnh dựng dữ liệu bị khóa trong cấu hình chạy thật; chỉ mở trong tiến trình con này, trên schema vừa tạo.
    code = ("import django;django.setup();from django.conf import settings;settings.ALLOW_DEMO_SEED=True;"
            "from django.core.management import call_command;import sys;"
            "import json;call_command('seed_showcase',accounts_file=sys.argv[1],**json.loads(sys.argv[2]))")
    result = subprocess.run([sys.executable, "-B", "-c", code, str(ACCOUNTS), json.dumps(showcase_names())], cwd=ROOT,
                            env=django_env(data), capture_output=True, text=True, encoding="utf-8")
    if result.returncode:
        (HOME / "logs/setup.log").write_text(result.stdout + result.stderr, encoding="utf-8")
        raise Stop(f"[LỖI] Không dựng được dữ liệu. Xem {HOME / 'logs/setup.log'}")
    say(result.stdout.strip())
    manage(data, "collectstatic", "--no-input")
    return data


def load_roster(data) -> None:
    if not ROSTER.exists():
        raise Stop(f'[LỖI] Chưa có danh sách. Hãy lưu tệp CSV có cột "Họ và tên" và "Ban" vào: {ROSTER}')
    say(manage(data, "load_club_roster", f"--file={ROSTER}", f"--accounts-file={ACCOUNTS}").strip())


def build_club() -> dict:
    """Cơ sở dữ liệu trống theo cơ cấu CLB, nạp họ tên và Ban; không có dữ liệu mẫu, không có tiền quỹ."""
    if not ROSTER.exists():
        load_roster(None)
    data = new_generation()
    say("Tạo bảng dữ liệu...")
    manage(data, "migrate", "--no-input", admin=True)
    load_roster(data)
    manage(data, "collectstatic", "--no-input")
    return data


# --- Lệnh ---------------------------------------------------------------------------------------------
def identity() -> dict | None:
    try:
        with urllib.request.urlopen(rt.URL + "__v800__/", timeout=4) as response:
            return json.load(response)
    except (OSError, ValueError):
        return None


def show_time():
    """Giờ diễn của sự kiện chính trong dữ liệu đang dùng."""
    with database(rt.active()["schema"]) as connection, connection.cursor() as cursor:
        cursor.execute("SELECT starts_at FROM events_event WHERE name = 'KMG ACOUSTIC NIGHT' ORDER BY id LIMIT 1")
        row = cursor.fetchone()
    return row[0] + timedelta(hours=7) if row else None


def start(_=None):
    first = not (HOME / "private.json").exists()
    if first:
        install()
    start_services()
    if HAND_MODEL.exists() and not (HOME / HAND_MODEL.name).exists():
        shutil.copyfile(HAND_MODEL, HOME / HAND_MODEL.name)
    if not (HOME / "runtime.json").exists():
        rt.write("runtime.json", build_club() if rt.CLUB else build_showcase())
    data = rt.active()
    site = identity()
    if port_open(rt.WEB) and (not site or site["marker"] != rt.MARKER):
        raise Stop(f"[LỖI] Cổng {rt.WEB} đang do chương trình khác sử dụng.")
    if not site:
        manage(data, "migrate", "--no-input", admin=True)
        manage(data, "collectstatic", "--no-input")
        spawn("web", [sys.executable, *WEB_ARGS], env=django_env(data), port=rt.WEB)
        spawn("scheduler", [sys.executable, *SCHEDULER_ARGS], env=django_env(data))
    site = identity()
    if not site or site["schema"] != data["schema"]:
        raise Stop(f"[LỖI] Trang web đang chạy không khớp dữ liệu hiện hành. Hãy chạy STOP_KMG_{rt.TOOLS} rồi START_KMG_{rt.TOOLS}.")
    say(f"SẴN SÀNG: {rt.URL}")
    say(f"Tài khoản: {ACCOUNTS}")
    when = show_time()
    if when and when < datetime.now():
        say("LƯU Ý: đêm nhạc trong dữ liệu đã qua. Chạy RESET_KMG_DEMO để ngày giờ mới lại theo hôm nay.")


def stop_web():
    stop_process("scheduler", "deployment.scheduler")
    stop_process("web", "deployment.v800.server")
    for _ in range(40):
        if not port_open(rt.WEB):
            return
        time.sleep(0.25)
    raise Stop(f"[LỖI] Cổng {rt.WEB} vẫn mở và không thuộc hồ sơ này. Không dừng tiến trình lạ.")


def stop(_=None):
    if not (HOME / "private.json").exists():
        return say(f"{TITLE} chưa được cài.")
    stop_web()
    if port_open(rt.REDIS):
        cache().shutdown(nosave=True)
    if port_open(rt.MYSQL):
        with database() as connection, connection.cursor() as cursor:
            cursor.execute("SHUTDOWN")
        # MySQL đóng cổng trước rồi mới ghi nốt dữ liệu; mở lại sớm hơn sẽ vướng khóa tệp.
        pid = (rt.read("pids.json") if (HOME / "pids.json").exists() else {}).get("mysql")
        for _ in range(240):
            if not port_open(rt.MYSQL) and not (pid and running(pid)):
                break
            time.sleep(0.25)
        else:
            raise Stop(f"[LỖI] MySQL của hồ sơ này chưa dừng sau một phút. Hãy chờ rồi chạy lại STOP_KMG_{rt.TOOLS}.")
    rt.write("pids.json", {})
    say(f"Đã dừng: {TITLE}. Các chương trình khác không bị ảnh hưởng.")


def check(_=None):
    results = []

    def step(label, probe):
        try:
            detail = probe()
            results.append(True)
            say(f"[ĐẠT]  {label}{': ' + str(detail) if detail else ''}")
        except (Exception, SystemExit) as exc:
            results.append(False)
            say(f"[LỖI]  {label}: {str(exc)[:160] or type(exc).__name__}")

    def fetch(path):
        with urllib.request.urlopen(rt.URL + path, timeout=15) as response:
            body = response.read()
            if response.status != 200:
                raise RuntimeError(response.status)
            return body

    def web():
        site = identity()
        if not site or site["schema"] != rt.active()["schema"]:
            raise RuntimeError("không phản hồi đúng bản trình diễn")
        return f"commit {site['commit'][:7]}"

    def home():
        if b"</html>" not in fetch(""):
            raise RuntimeError("trang chủ thiếu nội dung")

    def tables():
        counts = row_counts(rt.active()["schema"])
        return f"{len(counts)} bảng, {counts['accounts_user']} tài khoản"

    def migrations():
        manage(rt.active(), "migrate", "--check", admin=True)

    def periodic():
        status = rt.read("scheduler.json")
        age = int(time.time() - status["finished_at"]) // 60
        if not status["ok"] or age > 30:
            raise RuntimeError(f"lần chạy gần nhất {age} phút trước, kết quả {status['results']}")
        return f"{age} phút trước"

    def last_backup():
        found = sorted((HOME / "backups").glob("*.json"))
        if not found:
            raise RuntimeError(f"chưa có bản sao lưu, hãy chạy BACKUP_KMG_{rt.TOOLS}")
        return found[-1].stem

    def show():
        when = show_time()
        if not when or when < datetime.now():
            raise RuntimeError(f"đã qua, hãy chạy RESET_KMG_{rt.TOOLS}")
        return when.strftime("%H:%M %d/%m/%Y")

    def receiving():
        if not rt.recipient()["BANK_ACCOUNT"]:
            raise RuntimeError(f"chưa có tài khoản nhận tiền, trang thanh toán đang ẩn mã. Xem {rt.RECIPIENT}")

    def mail():
        """Đăng nhập thử máy chủ thư, không gửi thư nào."""
        import smtplib
        import ssl

        config = rt.read("mail.json")
        with smtplib.SMTP(config["host"], int(config["port"]), timeout=15) as server:
            server.starttls(context=ssl.create_default_context())
            try:
                server.login(config["user"], config["password"])
            except smtplib.SMTPAuthenticationError as exc:
                raise RuntimeError("mật khẩu ứng dụng không còn dùng được, hãy chạy lại CAI_THU_THAT") from exc

    def disk():
        free = shutil.disk_usage(HOME).free // 2**30
        if free < 3:
            raise RuntimeError(f"còn {free} GB")
        return f"còn {free} GB"

    if not (HOME / "runtime.json").exists():
        raise Stop(f"[LỖI] {TITLE} chưa được cài. Hãy chạy START_KMG_{rt.TOOLS}.")
    probes = (("MySQL riêng", tables), ("Redis riêng", lambda: cache().ping() and None), ("Trang web", web),
              ("Trang chủ", home), ("Bảng dữ liệu đúng phiên bản", migrations), ("Tác vụ định kỳ", periodic),
              ("Giờ đêm nhạc", show), ("QR nhận tiền", receiving), ("Bản sao lưu", last_backup), ("Dung lượng đĩa", disk))
    if (HOME / "mail.json").exists():
        probes += (("Gửi thư thật", mail),)
    for label, probe in probes:
        if probe not in (show, receiving) or not rt.CLUB:
            step(label, probe)
    if not all(results):
        raise Stop(1)
    say("Mọi hạng mục đều đạt.")


def open_browser(url, *, private=False):
    if private and CHROME.exists():
        # Hồ sơ trình duyệt riêng: không có tiện ích, lịch sử hay tài khoản cá nhân trên màn hình trình chiếu.
        subprocess.Popen([str(CHROME), f"--user-data-dir={HOME / 'browser'}", "--no-first-run", "--no-default-browser-check", url])
    else:
        os.startfile(url)


def open_demo(_=None):
    start()
    open_browser(rt.URL)


def open_local(_=None):
    start()
    open_browser(rt.URL, private=True)


def backup(_=None) -> Path:
    start_services()
    data = rt.active()
    folder = HOME / "backups"
    folder.mkdir(exist_ok=True)
    name = f"{datetime.now():%Y%m%d-%H%M%S}-{secrets.token_hex(2)}"
    archive, dump = folder / f"{name}.zip", folder / f"{name}.sql"
    try:
        with dump.open("xb") as output:
            mysql_tool("mysqldump", data["schema"], stdout=output)
        with zipfile.ZipFile(archive, "x", zipfile.ZIP_DEFLATED) as target:
            target.write(dump, "database.sql")
            storage = HOME / data["storage"]
            for file in sorted(p for p in storage.rglob("*") if p.is_file()):
                target.write(file, "files/" + file.relative_to(storage).as_posix())
    finally:
        dump.unlink(missing_ok=True)
    receipt = {"marker": rt.MARKER, "archive": archive.name, "sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
               "tables": row_counts(data["schema"])}
    (folder / f"{name}.json").write_text(json.dumps(receipt, indent=1), encoding="utf-8")
    say(f"Đã sao lưu {len(receipt['tables'])} bảng và tệp đính kèm: {archive}")
    return archive


@contextmanager
def switching():
    """Dừng web, đổi sang bộ dữ liệu mới; lỗi giữa chừng thì mở lại đúng bộ cũ."""
    previous = rt.active()
    stop_web()
    try:
        yield previous
    except BaseException:
        say("Có lỗi. Đang mở lại dữ liệu cũ...")
        stop_web()
        rt.write("runtime.json", previous)
        start()
        raise
    start()


def roster(_=None):
    """Nạp thêm người mới từ danh sách. Chạy lại nhiều lần không tạo trùng và không xóa ai."""
    if not rt.CLUB:
        raise Stop("[LỖI] Danh sách thành viên thật chỉ được nạp vào hồ sơ CLB.")
    start_services()
    load_roster(rt.active())


def reset(args):
    if rt.CLUB:
        raise Stop("[LỖI] Hồ sơ CLB giữ danh sách thật nên không có lệnh đặt lại. Cần quay về bản cũ thì khôi phục từ bản sao lưu.")
    if not (HOME / "runtime.json").exists():
        return start()
    if args.confirm != "RESET DEMO":
        say("Lệnh này sao lưu rồi dựng lại dữ liệu trình diễn V8 theo ngày hôm nay. Dữ liệu thật không bị ảnh hưởng.")
        if input("Nhập RESET DEMO để tiếp tục: ").strip() != "RESET DEMO":
            return say("Đã hủy, không thay đổi gì.")
    backup()
    with switching():
        cache().flushdb()
        rt.write("runtime.json", build_showcase())
    say("Đã đặt lại dữ liệu. Mật khẩu các tài khoản giữ nguyên.")


def restore(args):
    folder = HOME / "backups"
    receipts = sorted(folder.glob("*.json"))
    if not receipts:
        raise Stop("[LỖI] Chưa có bản sao lưu nào.")
    receipt_path = folder / f"{Path(args.name).stem}.json" if args.name else receipts[-1]
    if receipt_path not in receipts:
        raise Stop("[LỖI] Không có bản sao lưu này. Các bản hiện có: " + ", ".join(r.stem for r in receipts))
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    archive = folder / Path(receipt["archive"]).name
    if receipt["marker"] != rt.MARKER or hashlib.sha256(archive.read_bytes()).hexdigest() != receipt["sha256"]:
        raise Stop("[LỖI] Bản sao lưu đã bị thay đổi hoặc hỏng. Không khôi phục.")
    if args.confirm != "RESTORE DEMO":
        say(f"Khôi phục bản sao lưu {receipt_path.stem} của bản trình diễn V8. Dữ liệu hiện tại được sao lưu trước.")
        if input("Nhập RESTORE DEMO để tiếp tục: ").strip() != "RESTORE DEMO":
            return say("Đã hủy, không thay đổi gì.")
    backup()
    with switching():
        data = new_generation()
        storage = (HOME / data["storage"]).resolve()
        with zipfile.ZipFile(archive) as source:
            for item in source.namelist():
                if item.startswith("files/"):
                    target = (storage / item.removeprefix("files/")).resolve()
                    if storage not in target.parents:
                        raise Stop("[LỖI] Bản sao lưu chứa đường dẫn không hợp lệ.")
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(source.read(item))
            dump = storage / "database.sql"
            dump.write_bytes(source.read("database.sql"))
        with dump.open("rb") as stream:
            mysql_tool("mysql", data["schema"], stdin=stream)
        dump.unlink()
        if row_counts(data["schema"]) != receipt["tables"]:
            raise Stop("[LỖI] Số dòng sau khôi phục không khớp bản sao lưu.")
        with database(data["schema"]) as connection, connection.cursor() as cursor:
            cursor.execute("DELETE FROM django_session")
        cache().flushdb()
        rt.write("runtime.json", data)
    say("Đã khôi phục và đối chiếu số dòng của mọi bảng. Mọi người cần đăng nhập lại.")


def rollback(_=None):
    """Quay về bản trình diễn an toàn đang chạy độc lập, V8 dừng lại nhưng giữ nguyên dữ liệu."""
    # Cloudflare chặn tên trình khách mặc định của Python (mã 1010).
    request = urllib.request.Request(SAFE_DEMO, headers={"User-Agent": "KMG-check", "Accept": "text/html"})
    try:
        with urllib.request.urlopen(request, timeout=12) as response:
            alive = response.status == 200
    except OSError:
        alive = False
    if not alive:  # chưa có chỗ để quay về thì không tắt bản đang chạy
        raise Stop("[LỖI] Bản trình diễn an toàn không phản hồi nên V8 vẫn được giữ chạy. "
                   "Kiểm tra Internet, chạy START_KMG_LINK_CU rồi thử lại.")
    stop()
    say("Bản trình diễn an toàn V7.3.6 đang hoạt động.")
    os.startfile(SAFE_DEMO)


def mailbox(_=None):
    """Thư mới nhất của bản trình diễn, thay cho Gmail khi không có Internet."""
    if (HOME / "mail.json").exists():
        say("Đang bật gửi thư thật: người đăng ký nhận mã ở hộp thư của họ."
            + ("" if rt.ONLINE else " Dưới đây là bản lưu trên máy, dùng khi thư tới chậm hoặc mất mạng.") + "\n")
    files = sorted((HOME / rt.active()["storage"] / "mail").glob("*.log"), key=lambda p: p.stat().st_mtime)
    letters = []
    for file in files[-40:]:
        for part in file.read_bytes().split(b"-" * 79):  # một tệp có thể chứa nhiều thư gửi cùng lúc
            if part.strip():
                mail = message_from_bytes(part.lstrip(), policy=policy.default)
                body = mail.get_body(("plain",))
                letters.append((mail["Subject"], mail["To"], body.get_content().strip() if body else ""))
    if not letters:
        return say("Chưa có thư nào.")
    # Thư nhắc lịch tới liên tục, nên thư có mã xác minh mới nhất luôn được in cuối cùng, ngay trên dấu nhắc.
    codes = [letter for letter in letters if re.search(r"(?<!\d)\d{6}(?!\d)", letter[2])][-1:]
    for subject, to, text in [letter for letter in letters if letter not in codes][-2:] + codes:
        say(f"--- {subject}\nTới: {to}\n{text}\n")


ACTIONS = {"start": start, "stop": stop, "check": check, "open": open_demo, "local": open_local, "backup": backup,
           "reset": reset, "restore": restore, "roster": roster, "rollback": rollback, "mailbox": mailbox}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=ACTIONS)
    parser.add_argument("--name", default="", help="Tên bản sao lưu cần khôi phục; để trống là bản mới nhất.")
    parser.add_argument("--confirm", default="", help="Cụm từ xác nhận, dùng khi diễn tập tự động.")
    args = parser.parse_args()
    if os.name != "nt":
        raise Stop("Bộ công cụ này chỉ chạy trên Windows.")
    ACTIONS[args.action](args)


if __name__ == "__main__":
    main()
