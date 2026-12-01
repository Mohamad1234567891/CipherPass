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

Dialog used to add/edit a password and to add/rename a category.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable

from nicegui import ui

from Core.DataBase import (
    MAX_CATEGORY_LENGTH,
    MAX_PASSWORD_LENGTH,
    MAX_TITLE_LENGTH,
    MAX_USERNAME_LENGTH,
    Category,
    PasswordEntry,
)
from Core.passwords import generate_password

from .theme import StrengthMeter, button, icon_button, text_input

# (entry_id or None, category_id, title, username, password)
SavePassword = Callable[[int | None, int, str, str, str], Awaitable[object]]
# (category_id or None, name)
SaveCategory = Callable[[int | None, str], Awaitable[object]]


class Panel:
    def __init__(self, *, on_save_password: SavePassword, on_save_category: SaveCategory) -> None:
        self._on_save_password = on_save_password
        self._on_save_category = on_save_category
        self._mode = "password"
        self._entry_id: int | None = None
        self._category_id: int | None = None
        self._revealed = False

        with ui.dialog() as self.dialog, ui.card().classes("cp-dialog"):
            with ui.row().classes("w-full items-start no-wrap mb-5"):
                with ui.column().classes("gap-1 flex-1 min-w-0"):
                    self._heading = ui.label().classes("cp-dialog-title")
                    self._subheading = ui.label().classes("cp-dialog-subtitle")
                icon_button("close", "Close", self.dialog.close)

            # ----- password form ------------------------------------------ #
            with ui.column().classes("w-full gap-3") as self._password_form:
                self._title = text_input("Title", placeholder="e.g. Online banking").props(
                    f"maxlength={MAX_TITLE_LENGTH} autofocus"
                )
                self._username = text_input("Username or email").props(f"maxlength={MAX_USERNAME_LENGTH}")
                self._password = text_input("Password", password=True).props(
                    f"maxlength={MAX_PASSWORD_LENGTH} autocomplete=new-password"
                ).classes("cp-secret")
                with self._password.add_slot("append"):
                    self._reveal_btn = icon_button("visibility", "Show password", self._toggle_reveal)
                    icon_button("auto_awesome", "Generate a strong password", self._generate)
                self._strength = StrengthMeter()
                self._password.on_value_change(lambda e: self._strength.update(e.value or ""))
                self._category = ui.select({}, label="Category").props(
                    "outlined options-dense behavior=menu"
                ).classes("cp-input w-full")

            # ----- category form ------------------------------------------ #
            with ui.column().classes("w-full gap-3") as self._category_form:
                self._category_name = text_input(
                    "Category name", placeholder="e.g. Banking, Work, Restaurants"
                ).props(f"maxlength={MAX_CATEGORY_LENGTH} autofocus")

            self._error = ui.label().classes("cp-error mt-4")
            self._error.set_visibility(False)

            with ui.row().classes("cp-dialog-actions"):
                button("Cancel", on_click=self.dialog.close, variant="ghost")
                self._save_btn = button("Save", icon="check", on_click=self._submit, variant="primary")

        for field in (self._title, self._username, self._password, self._category_name):
            field.on("keydown.enter", self._submit)
        # Never keep a secret in the hidden form once the dialog is closed.
        self.dialog.on_value_change(lambda e: None if e.value else self._password.set_value(""))

    # ----- opening --------------------------------------------------------- #
    def open_add_password(self, categories: list[Category], category_id: int | None) -> None:
        self._set_mode("password", "Add password", "Store a new login in your vault.")
        self._entry_id = None
        self._fill_password_form("", "", "", categories, category_id)
        self.dialog.open()

    def open_edit_password(self, entry: PasswordEntry, categories: list[Category]) -> None:
        self._set_mode("password", "Edit password", f"Update the details of “{entry.title}”.")
        self._entry_id = entry.id
        self._fill_password_form(entry.title, entry.username, entry.password, categories, entry.category_id)
        self.dialog.open()

    def open_add_category(self) -> None:
        self._set_mode("category", "New category", "Group related passwords together.")
        self._category_id = None
        self._category_name.set_value("")
        self.dialog.open()

    def open_rename_category(self, category: Category) -> None:
        self._set_mode("category", "Rename category", f"Choose a new name for “{category.name}”.")
        self._category_id = category.id
        self._category_name.set_value(category.name)
        self.dialog.open()

    # ----- internals ------------------------------------------------------- #
    def _set_mode(self, mode: str, heading: str, subheading: str) -> None:
        self._mode = mode
        self._heading.set_text(heading)
        self._subheading.set_text(subheading)
        self._password_form.set_visibility(mode == "password")
        self._category_form.set_visibility(mode == "category")
        self._show_error(None)
        self._set_busy(False)

    def _fill_password_form(
        self, title: str, username: str, password: str, categories: list[Category], category_id: int | None
    ) -> None:
        self._title.set_value(title)
        self._username.set_value(username)
        self._password.set_value(password)
        self._set_revealed(False)
        options = {c.id: c.name for c in categories}
        self._category.set_options(options)
        if category_id not in options:
            category_id = next(iter(options), None)
        self._category.set_value(category_id)

    def _toggle_reveal(self) -> None:
        self._set_revealed(not self._revealed)

    def _set_revealed(self, revealed: bool) -> None:
        self._revealed = revealed
        self._password.props(f"type={'text' if revealed else 'password'}")
        self._reveal_btn.props(f"icon={'visibility_off' if revealed else 'visibility'}")

    def _generate(self) -> None:
        self._password.set_value(generate_password())
        self._set_revealed(True)

    def _show_error(self, message: str | None) -> None:
        self._error.set_text(message or "")
        self._error.set_visibility(bool(message))

    def _set_busy(self, busy: bool) -> None:
        if busy:
            self._save_btn.props("loading")
        else:
            self._save_btn.props(remove="loading")

    async def _submit(self) -> None:
        if self._mode == "password":
            title = (self._title.value or "").strip()
            username = (self._username.value or "").strip()
            password = self._password.value or ""
            category_id = self._category.value
            if not title or not username or not password:
                self._show_error("Please fill in the title, username and password.")
                return
            if category_id is None:
                self._show_error("Please choose a category.")
                return
            action = self._on_save_password(self._entry_id, category_id, title, username, password)
        else:
            name = (self._category_name.value or "").strip()
            if not name:
                self._show_error("Please enter a category name.")
                return
            action = self._on_save_category(self._category_id, name)

        self._show_error(None)
        self._set_busy(True)
        try:
            await action
        except (ValueError, LookupError) as error:
            self._show_error(str(error))
            return
        finally:
            self._set_busy(False)

        self.dialog.close()
