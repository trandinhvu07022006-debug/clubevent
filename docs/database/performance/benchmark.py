"""Benchmark synthetic workloads on a dedicated, loopback MySQL test database."""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from http.client import HTTPConnection
from io import StringIO
import json
from math import ceil
import os
from pathlib import Path
import platform
import re
from socketserver import ThreadingMixIn
from threading import Barrier, Lock, Thread
from time import perf_counter, process_time
from urllib.parse import urlsplit
from wsgiref.simple_server import WSGIRequestHandler, WSGIServer, make_server

from django import get_version
from django.conf import settings
from django.core.cache import cache
from django.core.management import call_command
from django.core.wsgi import get_wsgi_application
from django.db import connection, connections
from django.db.models import Count
from django.test import Client, override_settings
from django.urls import reverse

from accounts.models import User
from aiassist.business_queries import query_finance_summary
from finance.services import compute_club_fund_summary
from organization.importers import _target_identity
from organization.models import Department
from organization.permissions import PermissionEngine
from programs import services as vault
from programs.models import AclPermissionLevel, ConfidentialDocument, DocumentACLEntry
from social.crypto import encrypt_message_text, generate_wrapped_dek, unwrap_dek
from social.models import ChatMessage, Conversation, ConversationMember, ConversationType
from social.services import list_conversations_for_user


def verify():
    name = str(connection.settings_dict["NAME"])
    if connection.vendor != "mysql" or not name.startswith("test_kmg_perf_"):
        raise RuntimeError("Dedicated performance database required")
    _target_identity()
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT VERSION(), @@collation_database, @@max_connections, "
            "@@innodb_buffer_pool_size, @@transaction_isolation, @@performance_schema"
        )
        version, collation, max_connections, buffer_pool, isolation, instrumented = cursor.fetchone()
    if not collation.startswith("utf8mb4_") or not instrumented:
        raise RuntimeError("utf8mb4 and performance_schema required")
    return dict(version=version, collation=collation, max_connections=max_connections,
                buffer_pool_bytes=buffer_pool, isolation=isolation, performance_schema=bool(instrumented))


def seed(scale):
    if connection.introspection.table_names():
        raise RuntimeError("Seeding requires an empty performance database")
    sink = StringIO()
    call_command("migrate", interactive=False, verbosity=0, stdout=sink)
    call_command("bootstrap_kmg", stdout=sink)
    call_command("seed_kmg", stdout=sink)
    output = StringIO()
    call_command("seed_staging", seed=2026, scale=scale, stdout=output)
    member = User.objects.get(username="thanhvien_daban")
    peer = User.objects.get(username="thanhvien_khong_guitar")
    for i in range(24):
        conversation = Conversation.objects.create(
            title=f"Synthetic PERF {i:02}", conv_type=ConversationType.CUSTOM_GROUP,
            created_by=member, encrypted_dek=generate_wrapped_dek(),
        )
        ConversationMember.objects.bulk_create([
            ConversationMember(conversation=conversation, user=member),
            ConversationMember(conversation=conversation, user=peer),
        ])
        dek = unwrap_dek(conversation.encrypted_dek)
        nonce, ciphertext = encrypt_message_text(dek=dek, plaintext="Synthetic PERF",
                                                   conversation_id=conversation.pk, sender_id=peer.pk)
        ChatMessage.objects.create(conversation=conversation, sender=peer, ciphertext=ciphertext, iv_nonce=nonce)
    busiest = Conversation.objects.annotate(total_messages=Count("messages")).order_by("-total_messages", "pk").first()
    ConversationMember.objects.get_or_create(conversation=busiest, user=member)
    return json.loads(output.getvalue().splitlines()[-1])["counts"]


def counts():
    from events.models import Event
    from finance.models import FinancialTransaction
    from notifications.models import Notification
    from operations.models import ClubTask, EventAttendance
    from registrations.models import Ticket
    return {model._meta.label: model.objects.count() for model in (
        User, Department, Event, Ticket, ClubTask, EventAttendance, FinancialTransaction,
        Conversation, ConversationMember, ChatMessage, Notification, ConfidentialDocument, DocumentACLEntry,
    )}


def status():
    names = ("Threads_connected", "Max_used_connections", "Innodb_row_lock_waits", "Innodb_row_lock_time", "Innodb_deadlocks")
    with connection.cursor() as cursor:
        placeholders = ", ".join(["%s"] * len(names))
        cursor.execute(f"SHOW GLOBAL STATUS WHERE Variable_name IN ({placeholders})", names)
        return {name.lower(): int(value) for name, value in cursor.fetchall()}


def digest_totals():
    with connection.cursor() as cursor:
        cursor.execute(
            """SELECT COALESCE(SUM(COUNT_STAR), 0), COALESCE(SUM(SUM_ROWS_EXAMINED), 0),
                      COALESCE(SUM(SUM_CREATED_TMP_DISK_TABLES), 0), COALESCE(SUM(SUM_SORT_ROWS), 0)
               FROM performance_schema.events_statements_summary_by_digest WHERE SCHEMA_NAME=DATABASE()"""
        )
        return dict(zip(("statements", "rows_examined", "disk_tmp", "sort_rows"), map(int, cursor.fetchone())))


def rss_mib():
    if platform.system() != "Windows":
        import resource
        return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1)
    from ctypes import POINTER, Structure, byref, c_size_t, c_ulong, sizeof, windll
    from ctypes.wintypes import BOOL, DWORD, HANDLE

    class Counters(Structure):
        _fields_ = [("size", c_ulong), ("faults", c_ulong)] + [
            (name, c_size_t) for name in ("peak", "working_set", "peak_paged", "paged",
                                         "peak_nonpaged", "nonpaged", "pagefile", "peak_pagefile")
        ]

    result = Counters()
    result.size = sizeof(result)
    current = windll.kernel32.GetCurrentProcess
    current.restype = HANDLE
    memory = windll.psapi.GetProcessMemoryInfo
    memory.argtypes = (HANDLE, POINTER(Counters), DWORD)
    memory.restype = BOOL
    if not memory(current(), byref(result), result.size):
        return None
    return round(result.peak / 2**20, 1)


def percentile(values, fraction):
    ordered = sorted(values)
    return round(ordered[ceil(len(ordered) * fraction) - 1] * 1000, 3) if ordered else None


def metrics(samples, elapsed, cpu):
    successful = [duration for duration, _, outcome in samples if outcome == "ok"]
    return {
        "requests": len(samples), "errors": sum(outcome == "error" for _, _, outcome in samples),
        "timeouts": sum(outcome == "timeout" for _, _, outcome in samples),
        "p50_ms": percentile(successful, .50), "p95_ms": percentile(successful, .95),
        "p99_ms": percentile(successful, .99), "throughput_s": round(len(successful) / elapsed, 2),
        "median_queries": percentile([n / 1000 for _, n, _ in samples if n is not None], .50),
        "cpu_s": round(cpu, 3), "peak_process_rss_mib": rss_mib(),
    }


def sample(operation, count_queries):
    queries = 0

    def track(execute, sql, params, many, context):
        nonlocal queries
        queries += 1
        return execute(sql, params, many, context)

    started = perf_counter()
    try:
        if count_queries:
            with connection.execute_wrapper(track):
                result = operation()
        else:
            result = operation()
        state = "ok" if result else "error"
    except TimeoutError:
        state = "timeout"
    return perf_counter() - started, queries if count_queries else None, state


def measure(operation, iterations=24, count_queries=True):
    for _ in range(4):
        if not operation():
            raise RuntimeError("Benchmark warm-up response was unsuccessful")
    db_before = digest_totals()
    wall, cpu = perf_counter(), process_time()
    samples = [sample(operation, count_queries) for _ in range(iterations)]
    report = metrics(samples, perf_counter() - wall, process_time() - cpu)
    db_after = digest_totals()
    report["mysql_digest_delta"] = {key: db_after[key] - db_before[key] for key in db_before}
    if report["mysql_digest_delta"]["statements"] <= 0:
        raise RuntimeError("Missing Performance Schema samples for this workload")
    return report


def query_profile(operation):
    primary_tables = Counter()

    def track(execute, sql, params, many, context):
        match = re.search(r"\b(?:FROM|UPDATE|INTO)\s+[`\"]?(\w+)", sql, re.IGNORECASE)
        primary_tables[match[1] if match else "(other)"] += 1
        return execute(sql, params, many, context)

    with connection.execute_wrapper(track):
        if not operation():
            raise RuntimeError("Query profile operation was unsuccessful")
    return dict(primary_tables)


def load_users(operation_factory, users, max_workers=16, repeats=3, count_queries=True):
    workers = min(users, max_workers)
    per_run = []
    for _ in range(repeats):
        start = []
        barrier = Barrier(workers + 1, action=lambda: start.append((perf_counter(), process_time())), timeout=45)
        lock = Lock()
        active = peak = 0

        def in_flight(operation):
            nonlocal active, peak
            with lock:
                active += 1
                peak = max(peak, active)
            try:
                return sample(operation, count_queries)
            finally:
                with lock:
                    active -= 1

        def run(index):
            try:
                operation = operation_factory(index)
                if not operation():
                    raise RuntimeError("Load warm-up failed")
                barrier.wait()
                return [in_flight(operation) for _ in range(index, users, workers)]
            except BaseException:
                barrier.abort()
                raise
            finally:
                connections.close_all()

        before = status()
        with ThreadPoolExecutor(max_workers=workers) as executor:
            futures = [executor.submit(run, idx) for idx in range(workers)]
            barrier.wait()
            samples = [entry for future in futures for entry in future.result(timeout=60)]
            wall, cpu = start[0]
            per_run.append(metrics(samples, perf_counter() - wall, process_time() - cpu))
            per_run[-1]["peak_requests_in_flight"] = peak
        after = status()
        per_run[-1]["mysql_global_delta"] = {
            key: after.get(key, 0) - before.get(key, 0)
            for key in ("innodb_row_lock_waits", "innodb_row_lock_time", "innodb_deadlocks")
        }
        per_run[-1]["max_used_connections"] = after.get("max_used_connections")
    return {"virtual_users": users, "workers": workers, "rounds": per_run}


def plan(sql, params):
    if not sql.lstrip().upper().startswith("SELECT "):
        raise ValueError("EXPLAIN ANALYZE restricted to benchmark SELECT statements")
    with connection.cursor() as cursor:
        cursor.execute("EXPLAIN FORMAT=JSON " + sql, params)
        estimated = json.loads(cursor.fetchone()[0])
        cursor.execute("EXPLAIN ANALYZE " + sql, params)
        actual = cursor.fetchone()[0]
    return {"estimated": estimated, "actual": actual}


def inbox_plans(actor):
    captured = {"memberships": [], "messages": []}

    def select(execute, sql, params, many, context):
        if sql.lstrip().upper().startswith("SELECT "):
            for key, table in (("memberships", "social_conversationmember"), ("messages", "social_chatmessage")):
                if f"FROM {connection.ops.quote_name(table)}" in sql:
                    captured[key].append((sql, params))
        return execute(sql, params, many, context)

    with connection.execute_wrapper(select):
        list_conversations_for_user(actor)
    if not all(captured.values()):
        raise RuntimeError("Inbox queries not captured for the benchmark persona")
    plans = {"inbox_memberships": plan(*captured["memberships"][0])}
    if "GROUP BY" in captured["messages"][0][0]:
        plans["inbox_latest_ids"] = plan(*captured["messages"][0])
        plans["inbox_latest_senders"] = plan(*captured["messages"][1])
    else:
        plans["inbox_legacy_message"] = plan(*captured["messages"][0])
    return plans


def indexes():
    with connection.cursor() as cursor:
        cursor.execute(
            """SELECT TABLE_NAME, INDEX_NAME, NON_UNIQUE, SEQ_IN_INDEX, COLUMN_NAME, SUB_PART,
                      INDEX_TYPE, IS_VISIBLE, COLLATION, EXPRESSION FROM information_schema.STATISTICS
               WHERE TABLE_SCHEMA=DATABASE() ORDER BY TABLE_NAME, INDEX_NAME, SEQ_IN_INDEX"""
        )
        rows = cursor.fetchall()
        cursor.execute(
            """SELECT TABLE_NAME, CONSTRAINT_NAME, COLUMN_NAME FROM information_schema.KEY_COLUMN_USAGE
               WHERE TABLE_SCHEMA=DATABASE() AND REFERENCED_TABLE_NAME IS NOT NULL
               ORDER BY TABLE_NAME, CONSTRAINT_NAME, ORDINAL_POSITION"""
        )
        fks = cursor.fetchall()
        cursor.execute(
            """SELECT TABLE_NAME, ENGINE, TABLE_COLLATION, INDEX_LENGTH FROM information_schema.TABLES
               WHERE TABLE_SCHEMA=DATABASE() AND TABLE_TYPE='BASE TABLE' ORDER BY TABLE_NAME"""
        )
        tables = cursor.fetchall()
    catalog = defaultdict(dict)
    for table, name, nonunique, _seq, column, sub, index_type, visible, direction, expression in rows:
        definition = catalog[table].setdefault(name, [nonunique, index_type, visible, []])
        definition[3].append((column, sub, direction, expression))
    manifest_path = Path(__file__).resolve().parents[1] / "data_readiness" / "data_source_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected = {row["table"] for row in manifest["tables"]}
    if {row[0] for row in tables} != expected or any(
        engine != "InnoDB" or not col.startswith("utf8mb4_") for _, engine, col, _ in tables
    ):
        raise RuntimeError("Unexpected schema for index audit")
    keys = defaultdict(list)
    for table, constraint, column in fks:
        keys[(table, constraint)].append(column)
    gaps = [f"{table}.{key}" for (table, key), cols in keys.items() if not any(
        item[2] == "YES" and [col for col, prefix, _, _ in item[3][:len(cols)] if prefix is None] == cols
        for item in catalog[table].values()
    )]
    duplicates = []
    prefix_overlaps = []
    for table, table_indexes in catalog.items():
        seen = {}
        for name, parts in table_indexes.items():
            code = json.dumps(parts, sort_keys=True)
            if code in seen:
                duplicates.append((table, seen[code], name))
            seen[code] = name
            if parts[:3] == [1, "BTREE", "YES"]:
                longer = next((
                    other for other, candidate in table_indexes.items()
                    if candidate[1:3] == parts[1:3] and len(candidate[3]) > len(parts[3])
                    and candidate[3][:len(parts[3])] == parts[3]
                ), None)
                if longer:
                    prefix_overlaps.append((table, name, longer))
    from django.apps import apps
    from django.db.migrations.executor import MigrationExecutor
    mismatches = [
        (model._meta.db_table, index.name)
        for model in apps.get_models(include_auto_created=True)
        for index in model._meta.indexes
        if index.name not in catalog.get(model._meta.db_table, {})
    ]
    executor = MigrationExecutor(connection)
    pending = len(executor.migration_plan(executor.loader.graph.leaf_nodes()))
    table_report = [
        {"table": table, "indexes": len(catalog[table]), "allocated_index_bytes": size}
        for table, _, _, size in tables
    ]
    return dict(tables=len(tables), total=sum(x["indexes"] for x in table_report), fk_count=len(keys),
                fk_gaps=gaps, exact_duplicates=duplicates, unmatched_model_indexes=mismatches,
                pending_migrations=pending, table_indexes=table_report, prefix_overlap_candidates=prefix_overlaps)


class QuietHandler(WSGIRequestHandler):
    def log_message(self, *args):
        pass


class BenchmarkServer(ThreadingMixIn, WSGIServer):
    daemon_threads = True
    request_queue_size = 32


def http_probe(event_path):
    with make_server("127.0.0.1", 0, get_wsgi_application(), BenchmarkServer, QuietHandler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            def request():
                http = HTTPConnection("127.0.0.1", server.server_port, timeout=10)
                try:
                    http.request("GET", event_path)
                    with http.getresponse() as response:
                        response.read()
                        return response.status == 200
                finally:
                    http.close()
            return measure(request, iterations=24, count_queries=False)
        finally:
            server.shutdown()
            thread.join(timeout=3)


def benchmark(metadata, *, workspace_only=False):
    member = User.objects.get(username="thanhvien_daban")
    admin = User.objects.filter(role="ADMIN").order_by("pk").first()
    if admin is None:
        raise RuntimeError("Synthetic admin missing")
    owner = Client(raise_request_exception=True)
    owner.force_login(admin)
    user = Client(raise_request_exception=True)
    user.force_login(member)
    guest = Client(raise_request_exception=True)
    dept = Department.objects.get(code="SPECIALTY")
    targets = {
        "dashboard": (user, reverse("pages:dashboard")),
        "workspace_home": (user, reverse("organization:workspace_home")),
        "members": (owner, reverse("accounts:user_list")),
        "department": (user, reverse("organization:department_detail", args=[dept.slug])),
        "events": (guest, reverse("events:list")),
        "tickets": (user, reverse("registrations:my_tickets")),
        "task_list": (user, reverse("operations:task_list")),
        "attendance_hub": (user, reverse("operations:event_hub")),
        "evaluation_hub": (user, reverse("evaluations:hub")),
        "finance_hub": (owner, reverse("finance:hub")),
        "inbox": (user, reverse("social:messaging_inbox")),
        "notifications": (user, reverse("notifications:list")),
        "history": (owner, reverse("accounts:audit_log")),
    }
    def visible_documents():
        if hasattr(vault, "count_accessible_documents"):
            return vault.count_accessible_documents(member)
        return len(vault.filter_accessible_documents(member))

    def visible_document_ids():
        actor = User.objects.get(pk=member.pk)
        if hasattr(vault, "_iter_accessible_document_ids"):
            return sorted(vault._iter_accessible_document_ids(actor))
        documents = ConfidentialDocument.objects.filter(is_archived=False).select_related("department")
        return sorted(doc.pk for doc in documents if vault.can_access_document(actor, doc, AclPermissionLevel.VIEW))

    services = {
        "workspace_document_count": lambda: {"count": visible_documents()},
        "inbox": lambda: list_conversations_for_user(member),
        "permissions": lambda: PermissionEngine.summarize_actor_context(member),
        "finance": compute_club_fund_summary,
        "ai_internal_finance": lambda: query_finance_summary(admin),
    }
    if workspace_only:
        services = {name: services[name] for name in ("workspace_document_count", "inbox")}
        targets = {name: targets[name] for name in ("workspace_home", "dashboard", "inbox", "events", "finance_hub")}
    start_status = status()
    service_stats = {name: measure(lambda action=operation: bool(action())) for name, operation in services.items()}
    request_stats = {name: measure(lambda client=client, path=path: client.get(path).status_code == 200)
                     for name, (client, path) in targets.items()}
    events = targets["events"][1]
    workspace_client, workspace_path = targets["workspace_home"]
    ids = visible_document_ids()
    count = visible_documents()
    if count != len(ids):
        raise RuntimeError("Workspace count disagrees with the visible document IDs")
    workspace = {
        "environment": metadata, "dataset": counts(), "service": service_stats, "request": request_stats,
        "visible_document_count": count, "visible_document_ids": ids, "http_loopback": http_probe(events),
        "vault_query_profile": query_profile(services["workspace_document_count"]),
        "workspace_query_profile": query_profile(lambda: workspace_client.get(workspace_path).status_code == 200),
    }
    if workspace_only:
        return workspace
    users = [int(level) for level in os.getenv("KMG_PERF_LOAD", "10,25,50,100").split(",") if level]
    if any(level not in (10, 25, 50, 100, 200) for level in users):
        raise ValueError("Unexpected load level")
    worker_limit = 16
    tokens = []
    for _ in range(min(max(users, default=0), worker_limit)):
        worker = Client(raise_request_exception=True)
        worker.force_login(member)
        tokens.append(worker.cookies[settings.SESSION_COOKIE_NAME].value)

    def inbox_worker(index):
        clone = Client(raise_request_exception=True)
        clone.cookies[settings.SESSION_COOKIE_NAME] = tokens[index]
        return lambda: clone.get(targets["inbox"][1]).status_code == 200

    loads = [load_users(inbox_worker, level, max_workers=worker_limit) for level in users]
    chat = list_conversations_for_user(member)
    public_result = [(row["id"], row["has_unread"], row["member_count"]) for row in chat]
    sample_conversation = chat[0]["id"]
    return {
        **workspace, "load_inbox_request": loads,
        "inbox_output": dict(count=len(chat), hash=sha256(json.dumps(public_result).encode()).hexdigest()),
        "mysql_global_before": start_status, "mysql_global_after": status(), "index_audit": indexes(),
        "plans": {
            **inbox_plans(member),
            "inbox_latest": plan("SELECT id, sender_id FROM social_chatmessage WHERE conversation_id=%s ORDER BY id DESC LIMIT 1", [sample_conversation]),
            "notifications": plan("SELECT id FROM notifications_notification WHERE user_id=%s AND is_read=0 ORDER BY created_at DESC LIMIT 20", [member.pk]),
            "events": plan("SELECT id FROM events_event WHERE visibility=%s ORDER BY starts_at LIMIT 9", ["PUBLIC"]),
            "finance": plan("SELECT SUM(amount) FROM finance_financialtransaction WHERE status=%s", ["CONFIRMED"]),
        },
    }


def host_resources():
    if platform.system() == "Windows":
        from ctypes import Structure, byref, c_uint32, c_uint64, sizeof, windll
        from winreg import HKEY_LOCAL_MACHINE, OpenKey, QueryValueEx

        class Memory(Structure):
            _fields_ = [("length", c_uint32), ("load", c_uint32)] + [
                (name, c_uint64) for name in ("physical", "available", "pagefile", "pagefile_available",
                                               "virtual", "virtual_available", "extended")
            ]

        ram = Memory()
        ram.length = sizeof(ram)
        capacity = ram.physical if windll.kernel32.GlobalMemoryStatusEx(byref(ram)) else None
        with OpenKey(HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
            model, _ = QueryValueEx(key, "ProcessorNameString")
    else:
        capacity = os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")
        cpu = Path("/proc/cpuinfo").read_text(encoding="utf-8")
        model = next((line.split(":", 1)[1].strip() for line in cpu.splitlines() if line.startswith("model name")),
                     platform.machine())
    return {"cpu_model": model.strip(), "ram_gib": round(capacity / 2**30, 2) if capacity else None}


def run():
    configuration = verify()
    mode = os.getenv("KMG_PERF_MODE", "measure")
    if mode == "setup":
        scale = os.getenv("KMG_PERF_SCALE", "medium")
        print("PERF_SEED=" + json.dumps(seed(scale), sort_keys=True))
        return
    if mode not in ("measure", "measure_workspace"):
        raise ValueError("Unknown benchmark mode")
    cache_url = os.getenv("KMG_PERF_REDIS_URL", "")
    cache_config = settings.CACHES
    redis_version = None
    if cache_url:
        endpoint = urlsplit(cache_url)
        if (
            (endpoint.scheme, endpoint.hostname, endpoint.path) != ("redis", "127.0.0.1", "/2")
            or endpoint.query or endpoint.fragment
        ):
            raise RuntimeError("Use a dedicated loopback Redis database for benchmarking")
        from redis import Redis
        with Redis.from_url(cache_url, socket_timeout=5, socket_connect_timeout=5) as client:
            if not client.ping():
                raise RuntimeError("Dedicated Redis unavailable")
            redis_version = client.info("server")["redis_version"]
        cache_config = {"default": {"BACKEND": "django.core.cache.backends.redis.RedisCache", "LOCATION": cache_url,
                                    "KEY_PREFIX": "kmg-task04", "OPTIONS": {"socket_timeout": 5, "socket_connect_timeout": 5}}}
    configuration.update(python=platform.python_version(), system=platform.system(), cpu_logical=os.cpu_count(),
                         django=get_version(), redis_version=redis_version, **host_resources(),
                         connection_max_age=connection.settings_dict["CONN_MAX_AGE"], cache=cache_config["default"]["BACKEND"])
    with override_settings(CACHES=cache_config):
        cache.set("health", "synthetic", timeout=20)
        if cache.get("health") != "synthetic":
            raise RuntimeError("Benchmark cache round-trip failed")
        result = benchmark(configuration, workspace_only=(mode == "measure_workspace"))
        print("PERF_RESULT=" + json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    run()
