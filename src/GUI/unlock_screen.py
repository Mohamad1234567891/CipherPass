"""Full-page screen to create a new vault or unlock the existing one."""

from __future__ import annotations

from collections.abc import Awaitable, Callable

from nicegui import ui

from Core.config import MIN_PASSPHRASE_LENGTH

from .theme import StrengthMeter, button, text_input


class UnlockScreen:
    def __init__(self, *, create: bool, on_submit: Callable[[str], Awaitable[str | None]]) -> None:
        """``on_submit(passphrase)`` returns an error message, or ``None`` on success."""
        self._create = create
        self._on_submit = on_submit
        self._confirm: ui.input | None = None

        with ui.element("div").classes("cp-unlock-bg") as self.root:
            with ui.column().classes("cp-unlock-card items-center gap-0"):
                with ui.element("div").classes("cp-brand-logo cp-unlock-logo mb-5"):
                    ui.icon("lock" if not create else "shield", size="30px")
                ui.label("Create your vault" if create else "Welcome back").classes(
                    "text-2xl font-bold tracking-tight text-white"
                )
                ui.label(
                    "Choose a master passphrase to encrypt your passwords."
                    if create
                    else "Enter your master passphrase to unlock CipherPass."
                ).classes("text-sm text-[#7d8494] text-center mt-1 mb-7")

                with ui.column().classes("w-full gap-3"):
                    self._passphrase = text_input("Master passphrase", password=True).props(
                        "autofocus" + (" autocomplete=new-password" if create else "")
                    )
                    with self._passphrase.add_slot("prepend"):
                        ui.icon("key")
                    self._passphrase.on("keydown.enter", self._submit)

                    if create:
                        self._strength = StrengthMeter()
                        self._passphrase.on_value_change(lambda e: self._strength.update(e.value or ""))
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
                        icon="lock_open" if not create else "add_moderator",
                        on_click=self._submit,
                        variant="primary",
                    ).classes("w-full mt-2").style("min-height: 46px")

                with ui.row().classes("items-center gap-1.5 mt-7 text-[11px] text-[#5d6473]"):
                    ui.icon("verified_user", size="14px")
                    ui.label("AES-256-GCM · Argon2id · stored only on this device")

    def _show_error(self, message: str | None) -> None:
        self._error.set_text(message or "")
        self._error.set_visibility(bool(message))

    async def _submit(self) -> None:
        passphrase = self._passphrase.value or ""
        if not passphrase:
            return self._show_error("Please enter your passphrase.")
        if self._create:
            if len(passphrase) < MIN_PASSPHRASE_LENGTH:
                return self._show_error(f"The passphrase must be at least {MIN_PASSPHRASE_LENGTH} characters.")
            if self._confirm is not None and passphrase != self._confirm.value:
                return self._show_error("The passphrases do not match.")

        self._show_error(None)
        self._button.props("loading")
        self._passphrase.disable()
        error = await self._on_submit(passphrase)
        if error is None:
            return  # the page replaces this screen

        self._button.props(remove="loading")
        self._passphrase.enable()
        self._passphrase.set_value("")
        self._passphrase.run_method("focus")
        self._show_error(error)
