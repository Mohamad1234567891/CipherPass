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

Dialog showing a password entry, with copy, reveal, edit and delete actions.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime

from nicegui import ui

from Core.DataBase import PasswordEntry

from .theme import avatar, button, category_badge, icon_button

_MASK = "•" * 12


def _format_timestamp(value: str) -> str:
    try:
        moment = datetime.fromisoformat(value).astimezone()
    except ValueError:
        return value
    return f"{moment:%b} {moment.day}, {moment:%Y} at {moment:%H:%M}"


class PasswordDetails:
    def __init__(
        self,
        *,
        on_copy: Callable[[str, str], object],
        on_edit: Callable[[PasswordEntry], object],
        on_delete: Callable[[PasswordEntry], object],
    ) -> None:
        self._on_copy = on_copy
        self._on_edit = on_edit
        self._on_delete = on_delete
        self._entry: PasswordEntry | None = None
        self._revealed = False

        with ui.dialog() as self.dialog, ui.card().classes("cp-dialog"):
            self._render()
        # Remove the secret from the page as soon as the dialog closes.
        self.dialog.on_value_change(lambda e: None if e.value else self._clear())

    @property
    def entry_id(self) -> int | None:
        return self._entry.id if self._entry else None

    def open(self, entry: PasswordEntry) -> None:
        self._entry = entry
        self._revealed = False
        self._render.refresh()
        self.dialog.open()

    def close(self) -> None:
        self.dialog.close()

    def _clear(self) -> None:
        self._entry = None
        self._revealed = False
        self._render.refresh()

    def _toggle_reveal(self) -> None:
        self._revealed = not self._revealed
        self._render.refresh()

    @ui.refreshable_method
    def _render(self) -> None:
        entry = self._entry
        if entry is None:
            return

        with ui.row().classes("w-full items-center gap-4 no-wrap mb-6"):
            avatar(entry.title, entry.category_name, large=True)
            with ui.column().classes("gap-1 flex-1 min-w-0"):
                ui.label(entry.title).classes("cp-dialog-title truncate w-full")
                category_badge(entry.category_name).classes("mt-0")
            icon_button("close", "Close", self.close).classes("self-start")

        with ui.column().classes("w-full gap-3"):
            with ui.row().classes("cp-field items-center no-wrap"):
                with ui.column().classes("gap-0.5 flex-1 min-w-0"):
                    ui.label("Username").classes("cp-field-label")
                    ui.label(entry.username).classes("cp-field-value")
                icon_button("content_copy", "Copy username", lambda: self._on_copy(entry.username, "Username"))

            with ui.row().classes("cp-field items-center no-wrap"):
                with ui.column().classes("gap-0.5 flex-1 min-w-0"):
                    ui.label("Password").classes("cp-field-label")
                    ui.label(entry.password if self._revealed else _MASK).classes("cp-field-value cp-secret")
                icon_button(
                    "visibility_off" if self._revealed else "visibility",
                    "Hide password" if self._revealed else "Show password",
                    self._toggle_reveal,
                )
                icon_button("content_copy", "Copy password", lambda: self._on_copy(entry.password, "Password"))

        with ui.column().classes("w-full gap-0.5 mt-4"):
            ui.label(f"Created {_format_timestamp(entry.created_at)}").classes("cp-meta")
            if entry.updated_at != entry.created_at:
                ui.label(f"Last modified {_format_timestamp(entry.updated_at)}").classes("cp-meta")

        with ui.row().classes("cp-dialog-actions justify-between"):
            button("Delete", icon="delete_outline", on_click=lambda: self._on_delete(entry), variant="danger")
            button("Edit", icon="edit", on_click=lambda: self._on_edit(entry), variant="primary")
