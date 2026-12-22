"""Local-only synthetic QA server, with temporary storage and mock integrations."""
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
os.environ.update(DJANGO_SETTINGS_MODULE="config.settings_test", KMG_TEST_DB_ENGINE="sqlite", KMG_TEST_REDIS_URL="")
import django
django.setup()
from django.core.management import call_command
from django.conf import settings
from django.contrib.staticfiles.handlers import StaticFilesHandler
from django.core.wsgi import get_wsgi_application
from waitress import serve

if __name__ == "__main__":
    call_command("migrate", interactive=False, verbosity=0)
    call_command("seed_kmg")
    call_command("seed_staging",scale="smoke")
    call_command("seed_ai_knowledge")
    serve(StaticFilesHandler(get_wsgi_application()),host="127.0.0.1",port=19876,threads=4)
