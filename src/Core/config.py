"""Application-wide settings.

Every value can be overridden with an environment variable, which is handy for
testing (e.g. ``CIPHERPASS_VAULT=/tmp/test.cpv``).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

APP_NAME = "CipherPass"


def _int_env(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, default))
    except ValueError:
        return default


def default_vault_path() -> Path:
    """Per-user location of the encrypted vault file."""
    if override := os.environ.get("CIPHERPASS_VAULT"):
        return Path(override).expanduser()
    if os.name == "nt":
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    return base / APP_NAME / "vault.cpv"


VAULT_PATH = default_vault_path()

# Only listen on the loopback interface: the vault must never be reachable from the network.
HOST = "127.0.0.1"
PORT = _int_env("CIPHERPASS_PORT", 8080)
OPEN_BROWSER = os.environ.get("CIPHERPASS_NO_BROWSER") is None

MIN_PASSPHRASE_LENGTH = 10
AUTO_LOCK_SECONDS = _int_env("CIPHERPASS_AUTO_LOCK", 5 * 60)
CLIPBOARD_CLEAR_SECONDS = _int_env("CIPHERPASS_CLIPBOARD_CLEAR", 30)
