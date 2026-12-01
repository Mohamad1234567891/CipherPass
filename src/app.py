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

Page controller: connects the GUI components to the vault.

One ``VaultPage`` exists per browser tab. It shows the unlock screen first and
only builds the vault UI (and only reads data) after the passphrase has been
verified for that tab.
"""

from __future__ import annotations

import asyncio
import functools
import inspect
import time
from urllib.parse import quote
from collections.abc import Callable
from typing import Any

from nicegui import background_tasks, ui
from nicegui.events import KeyEventArguments

from Core.config import AUTO_LOCK_SECONDS, CLIPBOARD_CLEAR_SECONDS
from Core.DataBase import Category, DatabaseError, PasswordEntry, PasswordSummary
from Core.vault import (
    InvalidVaultNameError,
    Session,
    Vault,
    VaultCorruptedError,
    VaultError,
    VaultExistsError,
    VaultManager,
    VaultRegistry,
    WrongPassphraseError,
)
from GUI.action_buttons import create_action_buttons
from GUI.change_passphrase import ChangePassphraseDialog
from GUI.confirm_dialog import confirm
from GUI.panel import Panel
from GUI.password_card import password_card
from GUI.password_details import PasswordDetails
from GUI.sidebar import Sidebar
from GUI.theme import apply_page_theme, button, notify
from GUI.unlock_screen import UnlockScreen


def user_action(method: Callable) -> Callable:
    """Mark a handler as user activity (resets the auto-lock timer)."""
    if inspect.iscoroutinefunction(method):
        @functools.wraps(method)
        async def async_wrapper(self: VaultPage, *args: Any, **kwargs: Any) -> Any:
            self._last_activity = time.monotonic()
            return await method(self, *args, **kwargs)
        return async_wrapper

    @functools.wraps(method)
    def wrapper(self: VaultPage, *args: Any, **kwargs: Any) -> Any:
        self._last_activity = time.monotonic()
        return method(self, *args, **kwargs)
    return wrapper


class VaultPage:
    def __init__(self, registry: VaultRegistry, *, vault: str | None = None, create: bool = False) -> None:
        """``vault`` preselects a vault on the unlock screen; ``create`` opens the "new vault" form."""
        self._registry = registry
        self._manager: VaultManager | None = None  # set once a vault is unlocked
        self._client = ui.context.client
        self._session_id = self._client.id
        self._session = Session(on_change=self._on_external_change, on_lock=self._on_locked)
        self._vault: Vault | None = None
        self._deleted = False

        self._categories: list[Category] = []
        self._category_id: int | None = None  # None = "All Items"
        self._query = ""
        self._last_activity = time.monotonic()
        self._clipboard_token = 0

        self._client.on_delete(self._on_client_deleted)
        apply_page_theme()
        self._unlock_screen = UnlockScreen(
            vault_names=registry.names(),
            selected=registry.find(vault) or registry.most_recent(),
            create=create,
            on_unlock=self._unlock,
            on_create=self._create_vault,
        )

    # ===================================================================== #
    # Unlocking / locking
    # ===================================================================== #
    async def _unlock(self, name: str, passphrase: str) -> str | None:
        try:
            manager = self._registry.manager(name)
            vault = await manager.unlock(passphrase, self._session_id, self._session)
        except WrongPassphraseError:
            return "Incorrect passphrase. Please try again."
        except VaultCorruptedError as error:
            return f"The vault file could not be opened: {error}"
        except VaultError as error:  # e.g. the vault file was removed meanwhile
            return str(error)
        except OSError as error:
            return f"Could not access the vault file: {error.strerror}."
        return self._open(manager, vault)

    async def _create_vault(self, name: str, passphrase: str) -> str | None:
        try:
            manager = self._registry.new_manager(name)
            vault = await manager.create(passphrase, self._session_id, self._session)
        except (InvalidVaultNameError, VaultExistsError) as error:
            return str(error)
        except OSError as error:
            return f"Could not create the vault file: {error.strerror}."
        return self._open(manager, vault)

    def _open(self, manager: VaultManager, vault: Vault) -> None:
        """Show the vault UI once this tab has been authenticated."""
        if self._deleted:  # the tab was closed while the key was being derived
            manager.release(self._session_id)
            return None
        self._manager = manager
        self._vault = vault
        self._last_activity = time.monotonic()
        self._unlock_screen.root.delete()
        self._build_vault_ui()
        return None

    def _on_locked(self) -> None:
        """Called by the manager when the vault is locked (from any tab)."""
        name = self._manager.name if self._manager else ""
        self._vault = None
        self._manager = None
        if not self._deleted:
            with self._client.content:
                ui.navigate.to(f"/?vault={quote(name)}")

    @user_action
    def _lock(self) -> None:
        self._manager.lock_all()

    def _on_client_deleted(self) -> None:
        self._deleted = True
        self._leave_vault()

    def _leave_vault(self) -> None:
        """Stop using the vault in this tab (it stays open for other tabs)."""
        self._vault = None
        if self._manager is not None:
            self._manager.release(self._session_id)
            self._manager = None

    def _check_idle(self) -> None:
        if self._vault and time.monotonic() - self._last_activity > AUTO_LOCK_SECONDS:
            # Only this tab is locked; other active tabs keep working.
            name = self._manager.name
            self._leave_vault()
            ui.navigate.to(f"/?vault={quote(name)}")

    @user_action
    def _switch_vault(self, name: str) -> None:
        self._leave_vault()
        ui.navigate.to(f"/?vault={quote(name)}")

    @user_action
    def _new_vault(self) -> None:
        self._leave_vault()
        ui.navigate.to("/?create=1")

    def _notify(self, message: str, kind: str = "positive") -> None:
        # Use the page root as context: the element that triggered the action
        # (a dialog, a menu) may already have been removed.
        if not self._deleted:
            with self._client.content:
                notify(message, kind)

    @property
    def _db(self):
        if self._vault is None:
            raise VaultError("The vault is locked.")
        return self._vault.db

    # ===================================================================== #
    # Layout
    # ===================================================================== #
    def _build_vault_ui(self) -> None:
        with self._client.content:
            self._sidebar = Sidebar(
                vault_name=self._manager.name,
                list_vaults=self._registry.names,
                on_switch_vault=self._switch_vault,
                on_new_vault=self._new_vault,
                on_select=self._select_category,
                on_add_category=self._open_add_category,
                on_rename_category=self._open_rename_category,
                on_delete_category=self._delete_category,
                on_change_passphrase=self._open_change_passphrase,
                on_lock=self._lock,
            )

            with ui.column().classes("w-full max-w-6xl mx-auto px-4 sm:px-8 py-6 sm:py-8 gap-6") as self._main:
                with ui.row().classes("w-full items-center gap-3 no-wrap"):
                    ui.button(icon="menu", on_click=self._sidebar.drawer.toggle, color=None).props(
                        "flat round"
                    ).classes("lg:hidden cp-icon-btn")
                    with ui.column().classes("gap-0.5 flex-1 min-w-0"):
                        self._title = ui.label().classes("cp-page-title truncate w-full")
                        self._subtitle = ui.label().classes("cp-page-subtitle")
                    create_action_buttons(
                        on_add_category=self._open_add_category,
                        on_add_password=self._open_add_password,
                    )

                self._search = ui.input(
                    placeholder="Search all passwords by title or username",
                    on_change=lambda e: self._on_search(e.value),
                ).props("outlined clearable debounce=150 spellcheck=false autocomplete=off").classes(
                    "cp-input cp-search w-full"
                )
                with self._search.add_slot("prepend"):
                    ui.icon("search")
                with self._search.add_slot("append"):
                    ui.label("/").classes("cp-kbd max-sm:hidden")

                self._render_entries()

            self._panel = Panel(on_save_password=self._save_password, on_save_category=self._save_category)
            self._details = PasswordDetails(
                on_copy=self._copy, on_edit=self._open_edit_password, on_delete=self._delete_password
            )
            self._passphrase_dialog = ChangePassphraseDialog(on_submit=self._change_passphrase)

            ui.keyboard(on_key=self._on_key, ignore=["input", "select", "textarea"])
            ui.timer(10, self._check_idle)

        self._refresh()

    def _refresh(self) -> None:
        """Reload categories and the visible entries from the database."""
        db = self._db
        self._categories = db.list_categories()
        if self._category_id is not None and all(c.id != self._category_id for c in self._categories):
            self._category_id = None  # selected category was deleted
        self._sidebar.set_data(self._categories, db.count_passwords(), self._category_id)
        self._render_entries.refresh()

    @ui.refreshable_method
    def _render_entries(self) -> None:
        if self._vault is None:
            return
        db = self._db

        if self._query:
            entries = db.search_passwords(self._query)
            self._title.set_text("Search results")
            noun = "match" if len(entries) == 1 else "matches"
            self._subtitle.set_text(f"{len(entries)} {noun} across all categories")
        else:
            entries = db.list_passwords(self._category_id)
            self._title.set_text(self._category_name(self._category_id))
            noun = "password" if len(entries) == 1 else "passwords"
            self._subtitle.set_text(f"{len(entries)} {noun}")

        if entries:
            with ui.element("div").classes("cp-grid"):
                for entry in entries:
                    password_card(
                        entry,
                        on_open=self._open_details,
                        on_copy_username=self._copy_username,
                        on_copy_password=self._copy_password,
                    )
        elif self._query:
            self._empty_state("search_off", f"No results for “{self._query}”",
                              "Search looks at titles and usernames in every category.")
        elif not self._categories:
            self._empty_state("shield", "Your vault is ready",
                              "Create your first category, then start adding passwords to it.",
                              "Add Category", "create_new_folder", self._open_add_category)
        elif self._category_id is None:
            self._empty_state("key", "No passwords yet", "Add your first password to get started.",
                              "Add Password", "add", self._open_add_password)
        else:
            self._empty_state("key", f"No passwords in {self._category_name(self._category_id)} yet",
                              "Passwords you add to this category will show up here.",
                              "Add Password", "add", self._open_add_password)

    @staticmethod
    def _empty_state(icon: str, title: str, text: str, action: str | None = None,
                     action_icon: str | None = None, on_action: Callable | None = None) -> None:
        with ui.column().classes("cp-empty gap-2"):
            with ui.element("div").classes("cp-empty-icon mb-3"):
                ui.icon(icon, size="30px")
            ui.label(title).classes("text-lg font-semibold text-white")
            ui.label(text).classes("text-sm text-[#7d8494] max-w-sm")
            if action:
                button(action, icon=action_icon, on_click=on_action, variant="primary").classes("mt-4")

    def _category_name(self, category_id: int | None) -> str:
        if category_id is None:
            return "All Items"
        return next((c.name for c in self._categories if c.id == category_id), "All Items")

    # ===================================================================== #
    # Navigation & search
    # ===================================================================== #
    @user_action
    def _select_category(self, category_id: int | None) -> None:
        self._category_id = category_id
        if self._query:
            self._query = ""
            self._search.set_value("")  # triggers a refresh via on_change
        self._render_entries.refresh()

    @user_action
    def _on_search(self, value: str | None) -> None:
        query = (value or "").strip()
        if query != self._query:
            self._query = query
            self._render_entries.refresh()

    @user_action
    def _on_key(self, event: KeyEventArguments) -> None:
        if event.action.keydown and event.key == "/":
            self._search.run_method("focus")

    def _on_external_change(self) -> None:
        if self._vault is not None and not self._deleted:
            self._refresh()

    # ===================================================================== #
    # Persistence
    # ===================================================================== #
    async def _persist(self) -> None:
        """Encrypt and save the vault, then refresh this and every other tab."""
        try:
            await self._vault.save()
        except OSError as error:
            self._notify(f"Could not save the vault: {error.strerror}", "negative")
        self._refresh()
        if self._manager is not None:
            self._manager.notify_change(self._session_id)

    # ===================================================================== #
    # Categories
    # ===================================================================== #
    @user_action
    def _open_add_category(self) -> None:
        self._panel.open_add_category()

    @user_action
    def _open_rename_category(self, category: Category) -> None:
        self._panel.open_rename_category(category)

    @user_action
    async def _save_category(self, category_id: int | None, name: str) -> None:
        if category_id is None:
            new_id = self._db.add_category(name)
            self._category_id = new_id
            self._query = ""
            self._search.set_value("")
            await self._persist()
            self._notify(f"Category “{name}” created", "positive")
        else:
            self._db.rename_category(category_id, name)
            await self._persist()
            self._notify("Category renamed", "positive")

    @user_action
    async def _delete_category(self, category: Category) -> None:
        count = category.password_count
        detail = (
            f"This will also permanently delete {count} password{'s' if count != 1 else ''} in it."
            if count else "The category is empty."
        )
        if not await confirm(f"Delete “{category.name}”?", f"{detail} This cannot be undone."):
            return
        try:
            self._db.delete_category(category.id)
        except DatabaseError as error:
            self._notify(str(error), "negative")
            return
        await self._persist()
        self._notify(f"Category “{category.name}” deleted", "info")

    # ===================================================================== #
    # Passwords
    # ===================================================================== #
    @user_action
    def _open_add_password(self) -> None:
        if not self._categories:
            self._notify("Create a category first — every password belongs to one.", "info")
            self._panel.open_add_category()
            return
        self._panel.open_add_password(self._categories, self._category_id)

    @user_action
    def _open_edit_password(self, entry: PasswordEntry) -> None:
        self._details.close()
        self._panel.open_edit_password(self._db.get_password(entry.id), self._categories)

    @user_action
    async def _save_password(
        self, entry_id: int | None, category_id: int, title: str, username: str, password: str
    ) -> None:
        if entry_id is None:
            self._db.add_password(category_id, title, username, password)
            message = f"“{title}” added"
        else:
            self._db.update_password(entry_id, category_id, title, username, password)
            message = f"“{title}” updated"
        await self._persist()
        self._notify(message, "positive")

    @user_action
    async def _delete_password(self, entry: PasswordEntry) -> None:
        if not await confirm(f"Delete “{entry.title}”?", "This password will be permanently removed."):
            return
        try:
            self._db.delete_password(entry.id)
        except DatabaseError as error:
            self._notify(str(error), "negative")
            return
        self._details.close()
        await self._persist()
        self._notify(f"“{entry.title}” deleted", "info")

    @user_action
    def _open_details(self, summary: PasswordSummary) -> None:
        try:
            self._details.open(self._db.get_password(summary.id))
        except DatabaseError:
            self._notify("This password no longer exists.", "warning")
            self._refresh()

    # ===================================================================== #
    # Clipboard
    # ===================================================================== #
    @user_action
    def _copy_username(self, summary: PasswordSummary) -> None:
        self._copy(summary.username, "Username")

    @user_action
    def _copy_password(self, summary: PasswordSummary) -> None:
        try:
            secret = self._db.get_password(summary.id).password
        except DatabaseError:
            self._notify("This password no longer exists.", "warning")
            return
        self._copy(secret, "Password")

    @user_action
    def _copy(self, text: str, what: str) -> None:
        ui.clipboard.write(text)
        if what == "Password" and CLIPBOARD_CLEAR_SECONDS > 0:
            self._notify(f"Password copied · clipboard clears in {CLIPBOARD_CLEAR_SECONDS}s", "positive")
            self._clipboard_token += 1
            background_tasks.create(self._clear_clipboard_later(self._clipboard_token))
        else:
            self._notify(f"{what} copied", "positive")

    async def _clear_clipboard_later(self, token: int) -> None:
        await asyncio.sleep(CLIPBOARD_CLEAR_SECONDS)
        # Skip if another password was copied since (it restarts the countdown).
        if token == self._clipboard_token and not self._deleted:
            with self._client.content:
                ui.clipboard.write("")

    # ===================================================================== #
    # Passphrase
    # ===================================================================== #
    @user_action
    def _open_change_passphrase(self) -> None:
        self._passphrase_dialog.open()

    @user_action
    async def _change_passphrase(self, current: str, new: str) -> str | None:
        try:
            await self._vault.change_passphrase(current, new)
        except WrongPassphraseError:
            return "The current passphrase is incorrect."
        except OSError as error:
            return f"Could not save the vault: {error.strerror}."
        self._notify("Passphrase changed. Use the new one next time you unlock.", "positive")
        return None
