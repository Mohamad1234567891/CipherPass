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

Shared look & feel: stylesheet, colours and small reusable widgets.
"""

from __future__ import annotations

import zlib
from pathlib import Path

from nicegui import app, ui

from Core.passwords import estimate_strength

_STYLESHEET = Path(__file__).parent / "styles" / "cipherpass.css"

ACCENT = "#8b5cf6"

# Category colours are picked deterministically from the name, so a category
# always keeps the same colour without storing it in the database.
_PALETTE = ("#a78bfa", "#60a5fa", "#34d399", "#fbbf24", "#f472b6", "#22d3ee", "#fb923c", "#a3e635")

_ICON_KEYWORDS: tuple[tuple[tuple[str, ...], str], ...] = (
    (("bank", "financ", "money", "card", "credit", "pay", "crypto", "wallet"), "account_balance"),
    (("work", "office", "job", "business", "company"), "work"),
    (("game", "gaming", "steam", "xbox", "playstation"), "sports_esports"),
    (("social", "media", "facebook", "instagram", "twitter", "chat"), "forum"),
    (("shop", "store", "market", "amazon"), "shopping_bag"),
    (("restaurant", "food", "cafe", "delivery"), "restaurant"),
    (("mail", "email"), "mail"),
    (("school", "universit", "edu", "study", "college", "course"), "school"),
    (("travel", "flight", "hotel", "trip"), "flight"),
    (("stream", "music", "movie", "entertain", "video", "tv"), "movie"),
    (("health", "medical", "doctor", "insurance"), "health_and_safety"),
    (("dev", "code", "git", "server", "cloud"), "code"),
    (("wifi", "network", "router", "home"), "wifi"),
    (("important", "star", "fav", "vip", "personal", "private"), "star"),
)

_STRENGTH_COLORS = ("#f43f5e", "#fb923c", "#fbbf24", "#34d399", "#22c55e")


def setup_theme() -> None:
    """Application-wide Quasar colours. Call once, before ``ui.run``."""
    app.colors(
        primary=ACCENT,
        secondary="#334155",
        accent="#a78bfa",
        dark="#13161d",
        dark_page="#0c0e13",
        positive="#22c55e",
        negative="#f43f5e",
        info="#38bdf8",
        warning="#f59e0b",
        toast="#20252f",  # custom brand colour -> Quasar class "bg-toast"
    )


def apply_page_theme() -> None:
    """Per-page styling. Call at the top of every page function."""
    ui.dark_mode(True)
    ui.add_css(_STYLESHEET)


def category_color(name: str) -> str:
    return _PALETTE[zlib.crc32(name.casefold().encode()) % len(_PALETTE)]


def category_icon(name: str) -> str:
    lowered = name.casefold()
    for keywords, icon in _ICON_KEYWORDS:
        if any(word in lowered for word in keywords):
            return icon
    return "folder"


def tint(element: ui.element, category_name: str) -> ui.element:
    """Colour an element (avatar, badge, ...) with its category colour."""
    return element.style(f"--cp-tint: {category_color(category_name)}")


def avatar(title: str, category_name: str, *, large: bool = False) -> ui.element:
    initial = (title.strip()[:1] or "?").upper()
    classes = "cp-avatar cp-avatar-lg" if large else "cp-avatar"
    with tint(ui.element("div").classes(classes), category_name) as element:
        ui.label(initial)
    return element


def category_badge(category_name: str) -> ui.label:
    return tint(ui.label(category_name).classes("cp-badge"), category_name)  # type: ignore[return-value]


def button(
    text: str,
    *,
    icon: str | None = None,
    on_click=None,
    variant: str = "secondary",
    collapse_label: bool = False,
) -> ui.button:
    """Consistently styled button. ``variant``: primary, secondary, ghost, danger, danger-solid."""
    # color=None: colours come from the cp-btn-* classes, not Quasar's "primary".
    if collapse_label:
        # Icon always visible; label hidden on small screens.
        btn = ui.button(icon=icon, on_click=on_click, color=None)
        with btn:
            ui.label(text).classes("cp-btn-label ml-2")
    else:
        btn = ui.button(text, icon=icon, on_click=on_click, color=None)
    props = "unelevated no-caps" + (" flat" if variant == "ghost" else "")
    return btn.props(props).classes(f"cp-btn cp-btn-{variant}")


def icon_button(icon: str, tooltip: str, on_click=None, *, stop: bool = False) -> ui.button:
    """Small round icon button. ``stop`` keeps the click from reaching parent elements."""
    btn = ui.button(icon=icon, color=None).props("flat round dense size=sm").classes("cp-icon-btn")
    if on_click is not None or stop:
        btn.on("click.stop" if stop else "click", on_click or (lambda: None))
    btn.tooltip(tooltip)
    return btn


_TOAST_ICONS = {"positive": "check_circle", "negative": "error", "warning": "warning", "info": "info"}


def notify(message: str, kind: str = "positive") -> None:
    """Dark toast in the bottom-right corner with an icon coloured by ``kind``."""
    ui.notify(
        message,
        color="toast",
        icon=_TOAST_ICONS.get(kind, "info"),
        iconColor=kind,
        position="bottom-right",
        timeout=2500,
    )


def text_input(label: str, *, placeholder: str | None = None, password: bool = False, **kwargs) -> ui.input:
    field = ui.input(label, placeholder=placeholder, password=password, **kwargs)
    return field.props("outlined autocomplete=off spellcheck=false").classes("cp-input w-full")


class StrengthMeter:
    """Four-segment bar showing the estimated strength of a password."""

    def __init__(self) -> None:
        with ui.element("div").classes("cp-strength") as self.container:
            with ui.element("div").classes("cp-strength-track"):
                self._segments = [ui.element("div").classes("cp-strength-seg") for _ in range(4)]
            self._label = ui.label("").classes("cp-strength-label")
        self.update("")

    def update(self, password: str) -> None:
        if not password:
            for seg in self._segments:
                seg.style("background: var(--cp-border-strong)")
            self._label.set_text("")
            return
        strength = estimate_strength(password)
        color = _STRENGTH_COLORS[strength.score]
        filled = max(1, strength.score)
        for index, seg in enumerate(self._segments):
            seg.style(f"background: {color}" if index < filled else "background: var(--cp-border-strong)")
        self._label.set_text(strength.label)
        self._label.style(f"color: {color}")
