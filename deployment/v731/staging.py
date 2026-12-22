"""Run only the explicitly selected local QA revision on loopback."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
BRANCH = "fix/kmg-v7.3.1-stability"
PORT = 19881


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sha", required=True, help="Full approved local QA commit")
    args = parser.parse_args()
    if (git("branch", "--show-current") != BRANCH or git("rev-parse", "HEAD") != args.sha
            or git("status", "--porcelain", "--untracked-files=all")):
        parser.error("Expected a clean V7.3.1 worktree at the selected revision.")
    os.chdir(ROOT)
    sys.path.insert(0, str(ROOT))
    from deployment.windows.ui_staging import (
        StaticFilesHandler, call_command, get_wsgi_application, serve, settings,
    )
    engine = settings.DATABASES["default"]["ENGINE"]
    if (settings.SETTINGS_MODULE != "config.settings_test" or not engine.endswith(".sqlite3")
            or settings.AI_PROVIDER != "mock" or not settings.CACHES["default"]["BACKEND"].endswith("LocMemCache")):
        raise RuntimeError("Test profile required")
    call_command("migrate", interactive=False, verbosity=0)
    for command in ("seed_kmg", "seed_staging", "seed_ai_knowledge"):
        call_command(command, **({"scale": "smoke"} if command == "seed_staging" else {}))
    print(json.dumps(dict(version="7.3.1 QA", branch=BRANCH, sha=args.sha, cwd=str(ROOT),
                          commit_time=git("show", "-s", "--format=%cI"), pid=os.getpid(),
                          python=sys.executable, port=PORT, profile=settings.SETTINGS_MODULE,
                          engine=engine, static=str(settings.STATIC_ROOT))), flush=True)
    serve(StaticFilesHandler(get_wsgi_application()), host="127.0.0.1", port=PORT, threads=4)


if __name__ == "__main__":
    main()
