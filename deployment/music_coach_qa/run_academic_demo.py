"""Start the academic demo on loopback with a temporary SQLite database."""

import argparse
import os
import secrets
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", required=True, type=Path)
    parser.add_argument("--photos", type=Path, help="Existing verified Music Coach QA thumbnail directory.")
    parser.add_argument("--synthetic-kit", type=Path, help="Extracted synthetic fixture kit.")
    parser.add_argument("--synthetic-reports", type=Path, help="Directory containing synthetic run reports.")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    if not args.checkpoint.is_file():
        parser.error("Provide the existing MediaPipe .task checkpoint.")
    if args.photos is not None and not args.photos.is_dir():
        parser.error("Provide an existing QA photo directory.")
    if not 1024 <= args.port <= 65535:
        parser.error("Choose a port from 1024 to 65535.")

    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    os.environ.update(
        DJANGO_SETTINGS_MODULE="config.settings_test",
        KMG_ENV="test",
        KMG_TEST_DB_ENGINE="sqlite",
        MUSIC_COACH_RESEARCH_ENABLED="1",
        MUSIC_COACH_ENABLED="0",
        MUSIC_COACH_MODEL_PATH=str(args.checkpoint.resolve()),
        MUSIC_COACH_DEMO_PHOTOS=str(args.photos.resolve()) if args.photos else "",
        MUSIC_COACH_SYNTHETIC_KIT=str(args.synthetic_kit.resolve()) if args.synthetic_kit else "",
        MUSIC_COACH_SYNTHETIC_REPORTS=str(args.synthetic_reports.resolve()) if args.synthetic_reports else "",
    )
    import django
    from django.contrib.auth import get_user_model
    from django.core.management import call_command

    django.setup()
    call_command("migrate", interactive=False, verbosity=0)
    password = secrets.token_urlsafe(18)
    get_user_model().objects.create_superuser(username="demo-presenter", password=password)
    print(f"AI Studio: http://127.0.0.1:{args.port}/troly/huan-luyen/music-coach/demo/", flush=True)
    print(f"Temporary login: demo-presenter / {password}", flush=True)
    call_command("runserver", f"127.0.0.1:{args.port}", use_reloader=False)


if __name__ == "__main__":
    main()
