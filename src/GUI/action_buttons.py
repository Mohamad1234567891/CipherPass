"""The "Add Category" and "Add Password" buttons of the page header."""

from __future__ import annotations

from collections.abc import Callable

from nicegui import ui

from .theme import button


def create_action_buttons(
    *, on_add_category: Callable[[], object], on_add_password: Callable[[], object]
) -> None:
    with ui.row().classes("items-center gap-2 no-wrap"):
        button("Add Category", icon="create_new_folder", on_click=on_add_category,
               variant="secondary", collapse_label=True)
        button("Add Password", icon="add", on_click=on_add_password,
               variant="primary", collapse_label=True)
