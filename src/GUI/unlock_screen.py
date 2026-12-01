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

Full-page screen to unlock a vault or create a new one.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable

from nicegui import ui

from Core.config import DEFAULT_VAULT_NAME, MIN_PASSPHRASE_LENGTH
from Core.vault import MAX_VAULT_NAME_LENGTH

from .theme import StrengthMeter, button, text_input

# (vault name, passphrase) -> error message, or None on success
Submit = Callable[[str, str], Awaitable[str | None]]


class UnlockScreen:
    def __init__(
        self,
        *,
        vault_names: list[str],
        selected: str | None,
        create: bool,
        on_unlock: Submit,
        on_create: Submit,
    ) -> None:
        self._vault_names = vault_names
        self._selected = selected if selected in vault_names else (vault_names[0] if vault_names else None)
        # Without any vault, creating one is the only option.
        self._create = create or not vault_names
        self._on_unlock = on_unlock
        self._on_create = on_create

        with ui.element("div").classes("cp-unlock-bg") as self.root:
            with ui.column().classes("cp-unlock-card items-center gap-0"):
                self._render()

    # ----- rendering ------------------------------------------------------- #
    @ui.refreshable_method
    def _render(self) -> None:
        create = self._create
        with ui.element("div").classes("cp-brand-logo cp-unlock-logo mb-5"):
            ui.icon("add_moderator" if create else "lock", size="30px")

        if create:
            title = "Create a new vault" if self._vault_names else "Create your vault"
            subtitle = "Give it a name and a master passphrase to encrypt it."
        else:
            title = "Welcome back"
            subtitle = "Choose a vault and enter its master passphrase."
        ui.label(title).classes("text-2xl font-bold tracking-tight text-white")
        ui.label(subtitle).classes("text-sm text-[#7d8494] text-center mt-1 mb-7")

        with ui.column().classes("w-full gap-3"):
            if create:
                self._name = text_input("Vault name", placeholder="e.g. Personal, Work, Family").props(
                    f"maxlength={MAX_VAULT_NAME_LENGTH} autofocus"
                )
                if not self._vault_names:
                    self._name.set_value(DEFAULT_VAULT_NAME)
                with self._name.add_slot("prepend"):
                    ui.icon("inventory_2")
                self._name.on("keydown.enter", self._submit)
            else:
                self._vault = ui.select(
                    self._vault_names, value=self._selected, label="Vault"
                ).props("outlined behavior=menu").classes("cp-input w-full")
                self._vault.on_value_change(self._on_vault_changed)
                with self._vault.add_slot("prepend"):
                    ui.icon("inventory_2")

            self._passphrase = text_input("Master passphrase", password=True)
            self._passphrase.props("autocomplete=new-password" if create else "autofocus")
            with self._passphrase.add_slot("prepend"):
                ui.icon("key")
            self._passphrase.on("keydown.enter", self._submit)

            if create:
                strength = StrengthMeter()
                self._passphrase.on_value_change(lambda e: strength.update(e.value or ""))
                self._confirm = text_input("Confirm passphrase", password=True).props(
                    "autocomplete=new-password"
                )
                with self._confirm.add_slot("prepend"):
                    ui.icon("key")
                self._confirm.on("keydown.enter", self._submit)
                ui.label(
                    f"Use at least {MIN_PASSPHRASE_LENGTH} characters — a few random words work well. "
                    "There is no way to recover your passwords if you forget it."
                ).classes("cp-notice")

            self._error = ui.label().classes("cp-error")
            self._error.set_visibility(False)

            self._button = button(
                "Create vault" if create else "Unlock",
                icon="add_moderator" if create else "lock_open",
                on_click=self._submit,
                variant="primary",
            ).classes("w-full mt-2").style("min-height: 46px")

            if create and self._vault_names:
                button("Back to unlock", icon="arrow_back", on_click=lambda: self._set_mode(False),
                       variant="ghost").classes("w-full")
            elif not create:
                with ui.row().classes("w-full items-center gap-3 my-1 no-wrap"):
                    ui.element("div").classes("flex-1 h-px bg-[#2f3644]")
                    ui.label("or").classes("text-xs text-[#7d8494]")
                    ui.element("div").classes("flex-1 h-px bg-[#2f3644]")
                button("Create a new vault", icon="add", on_click=lambda: self._set_mode(True),
                       variant="secondary").classes("w-full")

        with ui.row().classes("items-center gap-1.5 mt-7 text-[11px] text-[#5d6473]"):
            ui.icon("verified_user", size="14px")
            ui.label("AES-256-GCM · Argon2id · stored only on this device")

    # ----- events ---------------------------------------------------------- #
    def _set_mode(self, create: bool) -> None:
        self._create = create
        self._render.refresh()

    def _on_vault_changed(self) -> None:
        self._selected = self._vault.value
        self._show_error(None)
        self._passphrase.set_value("")
        self._passphrase.run_method("focus")

    def _show_error(self, message: str | None) -> None:
        self._error.set_text(message or "")
        self._error.set_visibility(bool(message))

    async def _submit(self) -> None:
        passphrase = self._passphrase.value or ""
        if self._create:
            name = (self._name.value or "").strip()
            if not name:
                return self._show_error("Please enter a vault name.")
            if len(passphrase) < MIN_PASSPHRASE_LENGTH:
                return self._show_error(f"The passphrase must be at least {MIN_PASSPHRASE_LENGTH} characters.")
            if passphrase != self._confirm.value:
                return self._show_error("The passphrases do not match.")
            action = self._on_create(name, passphrase)
        else:
            if not self._vault.value:
                return self._show_error("Please choose a vault.")
            if not passphrase:
                return self._show_error("Please enter your passphrase.")
            action = self._on_unlock(self._vault.value, passphrase)

        self._show_error(None)
        self._button.props("loading")
        self._passphrase.disable()
        error = await action
        if error is None:
            return  # the page replaces this screen

        self._button.props(remove="loading")
        self._passphrase.enable()
        if not self._create:
            self._passphrase.set_value("")
            self._passphrase.run_method("focus")
        self._show_error(error)
