"""Isolated demo only. Select the dedicated runtime before importing Django."""
import os,sys,subprocess,json,hashlib,re
from pathlib import Path
from deployment.full_demo import environment as env
BASE=Path(__file__).resolve().parent
SHA=os.environ["KMG_RELEASE_SHA"]
HOST="kmg.vudz.workers.dev"
if os.environ.get('KMG_ACCESS_C')!='demo' or not env.QA:raise RuntimeError("Demo mode required")
if not re.fullmatch("[0-9a-f]{40}", SHA) or subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()!=SHA:
    raise RuntimeError("Check pinned release")
if subprocess.check_output(["git","status","--porcelain"]):
    raise RuntimeError("Check release worktree")
QA_HOME=Path(os.environ["LOCALAPPDATA"])/'KMG/full-demo-v7364-qa'
PROFILE=os.environ.get("KMG_DEMO_PROFILE", "qa")
if PROFILE not in ("qa","online"):raise RuntimeError("Unknown demo profile")
HOME=QA_HOME.parent/("full-demo-kmg-65-" + PROFILE)
env.HOME=HOME
env.REDIS_PORT=19970 if PROFILE=="qa" else 19971
env.ORIGIN_PORT=19868 if PROFILE=="qa" else 19869
env.HTTPS_PORT=18468 if PROFILE=="qa" else 18469
env.HOST=HOST
env.SCHEMA_PREFIX="kmg_qa65_" if PROFILE=="qa" else "kmg_demo65_"
env.MARKER="KMG_65_"+PROFILE.upper()
from deployment.full_demo import provision
def setup():
    from deployment.full_demo.environment import configure
    import django
    configure()
    os.environ["DJANGO_SETTINGS_MODULE"]="settings_c"
    django.setup()

