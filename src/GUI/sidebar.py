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

Left sidebar: brand, "All Items", the category list and vault actions.
"""

from __future__ import annotations

from collections.abc import Callable

from nicegui import ui

from Core.DataBase import Category

from .theme import category_icon, icon_button

ALL_ITEMS = None  # category id used for the "All Items" entry


class Sidebar:
    def __init__(
        self,
        *,
        vault_name: str,
        list_vaults: Callable[[], list[str]],
        on_switch_vault: Callable[[str], object],
        on_new_vault: Callable[[], object],
        on_select: Callable[[int | None], object],
        on_add_category: Callable[[], object],
        on_rename_category: Callable[[Category], object],
        on_delete_category: Callable[[Category], object],
        on_change_passphrase: Callable[[], object],
        on_lock: Callable[[], object],
    ) -> None:
        self._on_select = on_select
        self._on_add_category = on_add_category
        self._on_rename = on_rename_category
        self._on_delete = on_delete_category
        self._vault_name = vault_name
        self._list_vaults = list_vaults
        self._on_switch_vault = on_switch_vault
        self._on_new_vault = on_new_vault

        self._categories: list[Category] = []
        self._total = 0
        self._selected: int | None = ALL_ITEMS

        # value=None: open on wide screens, overlay drawer on small ones.
        with ui.left_drawer(value=None).props("width=272 breakpoint=1023").classes("cp-sidebar p-0") as self.drawer:
            with ui.column().classes("cp-sidebar-inner no-wrap"):
                # Brand + vault switcher
                with ui.element("div").classes("cp-vault-switcher").props(
                    'tabindex=0 role=button aria-label="Switch vault"'
                ):
                    with ui.element("div").classes("cp-brand-logo"):
                        ui.icon("shield", size="22px")
                    with ui.column().classes("gap-0 flex-1 min-w-0"):
                        ui.label("CipherPass").classes("text-[17px] font-bold tracking-tight text-white")
                        ui.label(vault_name).classes("text-xs text-[#a78bfa] truncate w-full font-medium")
                    ui.icon("unfold_more", size="20px").classes("text-[#7d8494]")
                    with ui.menu().props("anchor='bottom left' self='top left' auto-close").classes(
                        "cp-vault-menu"
                    ) as menu:
                        self._render_vault_menu()
                    # Re-read the vault list each time, another tab may have created one.
                    menu.on("before-show", lambda: self._render_vault_menu.refresh())

                with ui.scroll_area().classes("flex-1 w-full"):
                    self._render_nav()

                with ui.column().classes("w-full gap-1 p-3 border-t border-[#232833]"):
                    self._footer_item("key", "Change passphrase", on_change_passphrase)
                    self._footer_item("lock", "Lock vault", on_lock)

    # ----- public API ------------------------------------------------------ #
    def set_data(self, categories: list[Category], total: int, selected: int | None) -> None:
        self._categories = categories
        self._total = total
        self._selected = selected
        self._render_nav.refresh()

    def set_selected(self, category_id: int | None) -> None:
        self._selected = category_id
        self._render_nav.refresh()

    # ----- rendering ------------------------------------------------------- #
    @ui.refreshable_method
    def _render_vault_menu(self) -> None:
        ui.label("Vaults").classes("cp-section-label px-4 pt-3 pb-1")
        for name in self._list_vaults():
            current = name.casefold() == self._vault_name.casefold()
            with ui.menu_item(on_click=None if current else lambda n=name: self._on_switch_vault(n)).classes(
                "min-h-0 py-2 text-[#e8eaf0]"
            ):
                with ui.row().classes("items-center gap-3 no-wrap w-full"):
                    ui.icon("inventory_2", size="18px").classes("text-[#7d8494]")
                    ui.label(name).classes("text-sm flex-1 truncate")
                    if current:
                        ui.icon("check", size="18px").classes("text-[#8b5cf6]")
        ui.separator().classes("my-1 bg-[#2f3644]")
        self._menu_item("add", "Create new vault", self._on_new_vault)

    @ui.refreshable_method
    def _render_nav(self) -> None:
        with ui.column().classes("w-full gap-1 px-3"):
            self._nav_item(ALL_ITEMS, "All Items", "apps", self._total)

            with ui.row().classes("w-full items-center justify-between pl-3 pr-1 pt-5 pb-1 no-wrap"):
                ui.label("Categories").classes("cp-section-label")
                icon_button("add", "New category", self._on_add_category)

            if not self._categories:
                ui.label("No categories yet. Create one to start adding passwords.").classes(
                    "text-xs text-[#7d8494] px-3 py-2 leading-relaxed"
                )

            for category in self._categories:
                self._nav_item(category.id, category.name, category_icon(category.name),
                               category.password_count, category)

    def _nav_item(
        self, category_id: int | None, name: str, icon: str, count: int, category: Category | None = None
    ) -> None:
        classes = "cp-nav-item" + (" active" if category_id == self._selected else "")
        with ui.element("div").classes(classes).on("click", lambda: self._select(category_id)):
            ui.icon(icon).classes("cp-nav-icon")
            ui.label(name).classes("cp-nav-label")
            ui.label(str(count)).classes("cp-nav-count")
            if category is not None:
                with ui.button(icon="more_horiz", color=None).props("flat round dense size=sm").classes(
                    "cp-nav-more"
                ).on("click.stop", lambda: None):
                    with ui.menu().props("auto-close anchor='bottom right' self='top right'"):
                        self._menu_item("edit", "Rename", lambda c=category: self._on_rename(c))
                        self._menu_item("delete", "Delete", lambda c=category: self._on_delete(c), danger=True)

    @staticmethod
    def _menu_item(icon: str, text: str, on_click, *, danger: bool = False) -> None:
        color = "text-[#fb7185]" if danger else "text-[#e8eaf0]"
        with ui.menu_item(on_click=on_click).classes(f"min-h-0 py-2 {color}"):
            with ui.row().classes("items-center gap-3 no-wrap"):
                ui.icon(icon, size="18px")
                ui.label(text).classes("text-sm")

    @staticmethod
    def _footer_item(icon: str, text: str, on_click) -> None:
        with ui.element("div").classes("cp-nav-item").on("click", on_click):
            ui.icon(icon).classes("cp-nav-icon")
            ui.label(text).classes("cp-nav-label")

    # ----- events ---------------------------------------------------------- #
    async def _select(self, category_id: int | None) -> None:
        self.set_selected(category_id)
        self._on_select(category_id)
        # On small screens the drawer overlays the content: close it after a choice.
        if await ui.run_javascript("window.innerWidth < 1024"):
            self.drawer.hide()

