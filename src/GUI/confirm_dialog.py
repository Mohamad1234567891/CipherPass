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

Reusable "are you sure?" dialog.
"""

from __future__ import annotations

from nicegui import ui

from .theme import button


async def confirm(title: str, message: str, *, confirm_text: str = "Delete", danger: bool = True) -> bool:
    """Show a modal confirmation and return ``True`` if the user confirmed."""
    # Attach to the page root so the dialog survives refreshes of the element
    # that opened it (e.g. a sidebar menu).
    with ui.context.client.content:
        with ui.dialog() as dialog, ui.card().classes("cp-dialog cp-dialog-sm"):
            with ui.row().classes("items-start gap-4 no-wrap"):
                color = "#f43f5e" if danger else "#8b5cf6"
                with ui.element("div").classes("cp-avatar").style(f"--cp-tint: {color}"):
                    ui.icon("warning_amber" if danger else "help_outline", size="22px")
                with ui.column().classes("gap-1 min-w-0"):
                    ui.label(title).classes("cp-dialog-title")
                    ui.label(message).classes("cp-dialog-subtitle leading-relaxed")
            with ui.row().classes("cp-dialog-actions"):
                button("Cancel", on_click=lambda: dialog.submit(False), variant="ghost")
                button(confirm_text, on_click=lambda: dialog.submit(True),
                       variant="danger-solid" if danger else "primary")

    result = await dialog
    dialog.delete()
    return bool(result)
