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

Clickable card showing one password entry (title, username and category).

The secret itself is never part of the card; it is only fetched from the
database when the user copies or reveals it.
"""

from __future__ import annotations

from collections.abc import Callable

from nicegui import ui

from Core.DataBase import PasswordSummary

from .theme import avatar, category_badge, icon_button


def password_card(
    entry: PasswordSummary,
    *,
    on_open: Callable[[PasswordSummary], object],
    on_copy_username: Callable[[PasswordSummary], object],
    on_copy_password: Callable[[PasswordSummary], object],
) -> None:
    card = ui.element("div").classes("cp-card").props('tabindex=0 role=button')
    card.on("click", lambda: on_open(entry))
    card.on("keydown.enter", lambda: on_open(entry))

    with card:
        avatar(entry.title, entry.category_name)

        with ui.element("div").classes("cp-card-body"):
            ui.label(entry.title).classes("cp-card-title")
            ui.label(entry.username).classes("cp-card-username")
            category_badge(entry.category_name)

        with ui.element("div").classes("cp-card-actions"):
            icon_button("person", "Copy username", lambda: on_copy_username(entry), stop=True)
            icon_button("content_copy", "Copy password", lambda: on_copy_password(entry), stop=True)
