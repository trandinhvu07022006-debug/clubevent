"""Cấu hình cho bản chính thức trên Windows do chủ hệ thống chọn."""
import os
from pathlib import Path
from config.settings import *  # noqa: F401,F403

STATIC_ROOT = Path(os.environ["KMG_RELEASE_STATIC"])
