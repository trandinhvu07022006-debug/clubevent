"""Settings for the owner-selected Windows production release."""
import os
from pathlib import Path
from config.settings import *  # noqa: F401,F403

STATIC_ROOT = Path(os.environ["KMG_RELEASE_STATIC"])
