"""
This file is part of CipherPass, an open-source password manager that
keeps your passwords in an encrypted SQL database protected by a master
passphrase.

Copyright (c) 2026 Muhammed Bekiroğlu and the CipherPass contributors.

Original CipherPass repository: https://github.com/Mohamad1234567891/CipherPass

Muhammed Bekiroğlu (CipherPass team leader and top contributor) YouTube channel:
    https://www.youtube.com/@ALShajaraComputerScienceInstit

Licensed under the Mozilla Public License 2.0 with Additional Attribution
Terms — see the LICENSE file.
-------------------------------------------------------------------------------------------------------------------------------

Application-wide settings.

Every value can be overridden with an environment variable, which is handy for
testing (e.g. ``CIPHERPASS_VAULT_DIR=/tmp/test-vaults``).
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


def _data_dir() -> Path:
    """Per-user application data directory."""
    if os.name == "nt":
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    return base / APP_NAME


def default_vault_dir() -> Path:
    """Directory holding the encrypted vault files (one ``.cpv`` file per vault)."""
    if override := os.environ.get("CIPHERPASS_VAULT_DIR"):
        return Path(override).expanduser()
    return _data_dir() / "vaults"


VAULT_DIR = default_vault_dir()
# Single-vault location used by earlier versions; migrated into VAULT_DIR on start
# (never when a custom directory is configured, so tests can't touch real data).
LEGACY_VAULT_PATH: Path | None = None if "CIPHERPASS_VAULT_DIR" in os.environ else _data_dir() / "vault.cpv"
DEFAULT_VAULT_NAME = "My Vault"


# Only listen on the loopback interface: the vault must never be reachable from the network.
HOST = "127.0.0.1"
PORT = _int_env("CIPHERPASS_PORT", 8080)
OPEN_BROWSER = os.environ.get("CIPHERPASS_NO_BROWSER") is None

MIN_PASSPHRASE_LENGTH = 10
AUTO_LOCK_SECONDS = _int_env("CIPHERPASS_AUTO_LOCK", 5 * 60)
CLIPBOARD_CLEAR_SECONDS = _int_env("CIPHERPASS_CLIPBOARD_CLEAR", 30)
