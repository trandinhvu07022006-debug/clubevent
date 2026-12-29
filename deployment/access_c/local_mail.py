"""Get the demo sender password from a private Windows console, never from command arguments."""
import getpass
import sys
import warnings


def app_password(env):
    value = env.pop("KMG_GMAIL_APP_PASSWORD", "")
    if not value and env.get("KMG_GMAIL_INTERACTIVE") == "1":
        if not sys.stdin.isatty():
            raise RuntimeError("Gmail requires an interactive terminal")
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            value = getpass.getpass("Gmail App Password (hidden): ")
    value = value.replace(" ", "")
    if len(value) != 16 or not value.isascii() or not value.isalnum():
        raise RuntimeError("Missing or invalid Gmail App Password")
    return value
