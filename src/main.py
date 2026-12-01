"""CipherPass — start the application.

    .venv/bin/python src/main.py

The app is served on http://127.0.0.1:8080 (local machine only) and opens in
the default browser.
"""

from nicegui import ui

from app import VaultPage
from Core.config import APP_NAME, HOST, OPEN_BROWSER, PORT, VAULT_PATH
from Core.vault import VaultManager
from GUI.theme import setup_theme

manager = VaultManager(VAULT_PATH)


@ui.page("/")
def index() -> None:
    VaultPage(manager)


if __name__ in {"__main__", "__mp_main__"}:
    setup_theme()
    print(f"{APP_NAME} running at http://{HOST}:{PORT}  (vault: {VAULT_PATH})")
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
