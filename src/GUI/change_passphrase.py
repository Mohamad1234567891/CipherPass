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

Dialog for changing the master passphrase.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable

from nicegui import ui

from Core.config import MIN_PASSPHRASE_LENGTH

from .theme import StrengthMeter, button, icon_button, text_input


class ChangePassphraseDialog:
    def __init__(self, *, on_submit: Callable[[str, str], Awaitable[str | None]]) -> None:
        """``on_submit(current, new)`` returns an error message, or ``None`` on success."""
        self._on_submit = on_submit

        with ui.dialog() as self.dialog, ui.card().classes("cp-dialog"):
            with ui.row().classes("w-full items-start no-wrap mb-5"):
                with ui.column().classes("gap-1 flex-1"):
                    ui.label("Change passphrase").classes("cp-dialog-title")
                    ui.label("Your vault will be re-encrypted with the new passphrase.").classes(
                        "cp-dialog-subtitle"
                    )
                icon_button("close", "Close", self.dialog.close)

            with ui.column().classes("w-full gap-3"):
                self._current = text_input("Current passphrase", password=True).props("autofocus")
                self._new = text_input("New passphrase", password=True).props("autocomplete=new-password")
                self._strength = StrengthMeter()
                self._confirm = text_input("Confirm new passphrase", password=True).props(
                    "autocomplete=new-password"
                )
            self._new.on_value_change(lambda e: self._strength.update(e.value or ""))

            self._error = ui.label().classes("cp-error mt-4")
            self._error.set_visibility(False)

            with ui.row().classes("cp-dialog-actions"):
                button("Cancel", on_click=self.dialog.close, variant="ghost")
                self._save = button("Change passphrase", icon="key", on_click=self._submit, variant="primary")

        for field in (self._current, self._new, self._confirm):
            field.on("keydown.enter", self._submit)
        self.dialog.on_value_change(lambda e: None if e.value else self._reset())

    def open(self) -> None:
        self._reset()
        self.dialog.open()

    def _reset(self) -> None:
        for field in (self._current, self._new, self._confirm):
            field.set_value("")
        self._show_error(None)

    def _show_error(self, message: str | None) -> None:
        self._error.set_text(message or "")
        self._error.set_visibility(bool(message))

    async def _submit(self) -> None:
        current, new, confirm = self._current.value or "", self._new.value or "", self._confirm.value or ""
        if not current:
            return self._show_error("Enter your current passphrase.")
        if len(new) < MIN_PASSPHRASE_LENGTH:
            return self._show_error(f"The new passphrase must be at least {MIN_PASSPHRASE_LENGTH} characters.")
        if new != confirm:
            return self._show_error("The new passphrases do not match.")
        if new == current:
            return self._show_error("The new passphrase must be different from the current one.")

        self._show_error(None)
        self._save.props("loading")
        try:
            error = await self._on_submit(current, new)
        finally:
            self._save.props(remove="loading")
        if error:
            self._show_error(error)
        else:
            self.dialog.close()
