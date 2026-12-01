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

CipherPass — start the application.

    .venv/bin/python src/main.py

The app is served on http://127.0.0.1:8080 (local machine only) and opens in
the default browser.
"""

from nicegui import ui

from app import VaultPage
from Core.config import (
    APP_NAME,
    DEFAULT_VAULT_NAME,
    HOST,
    LEGACY_VAULT_PATH,
    OPEN_BROWSER,
    PORT,
    VAULT_DIR,
)
from Core.vault import VaultRegistry
from GUI.theme import setup_theme

registry = VaultRegistry(VAULT_DIR)


@ui.page("/")
def index(vault: str | None = None, create: bool = False) -> None:
    """``/?vault=<name>`` preselects a vault, ``/?create=1`` opens the "new vault" form."""
    VaultPage(registry, vault=vault, create=create)


if __name__ in {"__main__", "__mp_main__"}:
    registry.migrate_legacy(LEGACY_VAULT_PATH, DEFAULT_VAULT_NAME)
    setup_theme()
    print(f"{APP_NAME} running at http://{HOST}:{PORT}  (vaults: {VAULT_DIR})")
    ui.run(
        title=APP_NAME,
        favicon="🔐",
        host=HOST,
        port=PORT,
        dark=True,
        reload=False,
        show=OPEN_BROWSER,
        show_welcome_message=False,
    )
