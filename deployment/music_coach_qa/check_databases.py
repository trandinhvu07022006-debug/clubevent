"""Kiểm migration của Music Coach và nạp dữ liệu hai lần trên cơ sở dữ liệu dùng một lần."""

import argparse
from contextlib import suppress
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time


CHECKOUT = Path(__file__).resolve().parents[2]
SETTINGS = '--settings=config.settings_test'
SEED_CHECK = """
import hashlib
import json
from io import StringIO
from django.apps import apps
from django.core.management import call_command
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

print('Database backend:', connection.vendor)
call_command('migrate', interactive=False, verbosity=1)
executor = MigrationExecutor(connection)
assert not executor.migration_plan(executor.loader.graph.leaf_nodes()), 'Pending migrations'
models = sorted(apps.get_app_config('music_coach_data').get_models(), key=lambda model: model.__name__)

def snapshot():
    return {model.__name__: list(model.objects.order_by('pk').values()) for model in models}

def seed(*, apply):
    output = StringIO()
    call_command('seed_music_coach', apply=apply, stdout=output)
    print(output.getvalue().strip())
    return output.getvalue()

assert not any(snapshot().values()), 'Expected empty Music Coach tables in disposable database'
seed(apply=False)
assert not any(snapshot().values()), 'Dry run wrote rows'
assert 'Created 519; retained 0.' in seed(apply=True)
first = snapshot()
assert 'Created 0; retained 519.' in seed(apply=True)
assert first == snapshot(), 'Rerun changed rows'
counts = {name: len(rows) for name, rows in first.items()}
assert sum(counts.values()) == 519
assert (counts['Chord'], counts['Voicing'], counts['FingerPosition']) == (30, 60, 360)
print('Model counts:', json.dumps(counts, sort_keys=True))
print('Snapshot SHA-256:', hashlib.sha256(json.dumps(first, default=str, sort_keys=True).encode()).hexdigest())
call_command('check_music_coach')
"""


def manage(env, *args):
    print('manage.py', *args[:args.index('-c') + 1] if '-c' in args else args, SETTINGS, flush=True)
    subprocess.run([sys.executable, 'manage.py', *args, SETTINGS], cwd=CHECKOUT, env=env, check=True)


def verify(env):
    manage(env, 'check')
    manage(env, 'makemigrations', '--check', '--dry-run')
    payload = SEED_CHECK
    if env.get("KMG_SYNTHETIC_SQL_INPUT"):
        payload = """
import os
from aiassist.music_coach.research.synthetic_kit import load_kit, validate_kit
from music_coach_data.synthetic_sql import verify_registry
kit = load_kit(os.environ["KMG_SYNTHETIC_SQL_INPUT"])
validate_kit(kit)
""" + payload + """
print("SYNTHETIC_SQL=" + json.dumps(verify_registry(kit.metadata()), sort_keys=True))
"""
    manage(env, 'shell', '-c', payload)


def verify_mysql(env, executable, *, full_suite=False):
    import pymysql

    executable = executable.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix='kmg-coach-mysql-') as directory:
        root = Path(directory)
        args = [str(executable), '--no-defaults', f'--basedir={executable.parent.parent}',
                f'--datadir={root / "data"}', '--console']
        with socket.socket() as listener:
            listener.bind(('127.0.0.1', 0))
            port = listener.getsockname()[1]
        log_path = root / 'mysqld.log'
        with log_path.open('wb') as log:
            subprocess.run([*args, '--initialize-insecure'], stdout=log, stderr=subprocess.STDOUT, check=True)
            server = subprocess.Popen(
                [*args, '--bind-address=127.0.0.1', f'--port={port}', '--mysqlx=OFF'],
                stdout=log, stderr=subprocess.STDOUT,
            )
            try:
                for _ in range(40):
                    if server.poll() is not None:
                        raise RuntimeError('Disposable MySQL server exited before startup')
                    try:
                        connection = pymysql.connect(host='127.0.0.1', port=port, user='root', connect_timeout=1)
                        break
                    except pymysql.MySQLError:
                        time.sleep(.5)
                else:
                    raise RuntimeError('Disposable MySQL did not start')
                with connection, connection.cursor() as cursor:
                    cursor.execute('SELECT VERSION(), @@port, @@datadir')
                    version, active_port, datadir = cursor.fetchone()
                    if active_port != port or Path(datadir).resolve() != (root / 'data').resolve():
                        raise RuntimeError('Refusing to write outside the disposable MySQL instance.')
                    print('Disposable server:', version, flush=True)
                    cursor.execute('CREATE DATABASE kmg_coach_qa CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci')
                mysql_env = dict(env, KMG_TEST_DB_NAME='kmg_coach_qa', KMG_TEST_DB_TEST_NAME='test_kmg_coach_qa',
                                 KMG_TEST_DB_HOST='127.0.0.1', KMG_TEST_DB_PORT=str(port),
                                 KMG_TEST_DB_USER='root', KMG_TEST_DB_PASSWORD='')
                verify(mysql_env)
                if full_suite:
                    manage(mysql_env, 'test', '--noinput')
                else:
                    manage(mysql_env, 'test', 'aiassist.music_coach', 'music_coach_data', '--keepdb', '--noinput', '-v', '2')
            except BaseException:
                print(log_path.read_text(encoding='utf-8', errors='replace'), file=sys.stderr)
                raise
            finally:
                if server.poll() is None:
                    with suppress(pymysql.MySQLError):
                        with pymysql.connect(host='127.0.0.1', port=port, user='root', connect_timeout=2) as connection:
                            with connection.cursor() as cursor:
                                cursor.execute('SELECT @@datadir')
                                if Path(cursor.fetchone()[0]).resolve() == (root / 'data').resolve():
                                    cursor.execute('SHUTDOWN')
                    try:
                        server.wait(timeout=15)
                    except subprocess.TimeoutExpired:
                        server.kill()
                        server.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('backend', choices=['sqlite', 'mysql'])
    parser.add_argument('--mysqld', type=Path)
    parser.add_argument('--synthetic-kit', type=Path)
    parser.add_argument('--full-suite', action='store_true', help='Run the full MySQL regression suite.')
    args = parser.parse_args()
    if not __debug__:
        parser.error("Keep Python assertions enabled for the catalog check.")
    env = dict(os.environ, KMG_TEST_DB_ENGINE=args.backend, MUSIC_COACH_ENABLED='0', MUSIC_COACH_MODEL_PATH='',
               KMG_SYNTHETIC_SQL_INPUT=str(args.synthetic_kit.resolve()) if args.synthetic_kit else '',
               PYTHONUTF8='1', PYTHONUNBUFFERED='1', PYTHONOPTIMIZE='', PYTHONDONTWRITEBYTECODE='1')
    if args.backend == 'sqlite':
        verify(env)
    elif args.mysqld:
        verify_mysql(env, args.mysqld, full_suite=args.full_suite)
    else:
        parser.error('--mysqld is required for MySQL')


if __name__ == '__main__':
    main()
