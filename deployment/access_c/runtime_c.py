"""Chỉ dành cho bản trình diễn tách riêng. Chọn môi trường riêng trước khi nạp Django."""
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
HOME=QA_HOME.parent/("full-demo-kmg-67-qa" if PROFILE=="qa" else "full-demo-kmg-c")
env.HOME=HOME
env.REDIS_PORT=19974 if PROFILE=="qa" else 19969
env.ORIGIN_PORT=19871 if PROFILE=="qa" else 19867
env.HTTPS_PORT=18471 if PROFILE=="qa" else 18467
env.HOST=HOST
env.SCHEMA_PREFIX="kmg_qa67_" if PROFILE=="qa" else "kmg_qa64_c_"
env.MARKER="KMG_67_QA" if PROFILE=="qa" else "KMG_C_DEMO"
from deployment.full_demo import provision
def setup():
    from deployment.full_demo.environment import configure
    import django
    configure()
    os.environ["DJANGO_SETTINGS_MODULE"]="settings_c"
    django.setup()

