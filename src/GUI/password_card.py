from nicegui import ui

CATEGORY_STYLES = {
    "Work": "bg-blue-500/20 text-blue-300 border border-blue-400/40",
    "Personal": "bg-emerald-500/20 text-emerald-300 border border-emerald-400/40",
    "Social": "bg-purple-500/20 text-purple-300 border border-purple-400/40",
    "Banking": "bg-amber-500/20 text-amber-300 border border-amber-400/40",
    "Gaming": "bg-rose-500/20 text-rose-300 border border-rose-400/40",
    "Shopping": "bg-cyan-500/20 text-cyan-300 border border-cyan-400/40",
}

DEFAULT_BADGE = "bg-slate-500/20 text-slate-300 border border-slate-400/40"


def on_card_click(item: dict):
    # Your friend will write the click logic here
    pass


def password_card(item: dict):
    """
    Renders a compact clickable card where:
      - Left: Styled Name block on top, Title + Category underneath
      - Far right: Clickable chevron-down icon triggering on_card_click(item)
    """
    badge_classes = CATEGORY_STYLES.get(item.get("category", ""), DEFAULT_BADGE)

    with ui.card().classes(
        "w-full max-w-md bg-[#1a2129] text-slate-100 border-2 border-slate-600/80 "
        "hover:border-sky-400/50 rounded-xl px-3.5 py-2.5 shadow-md transition-colors cursor-pointer"
    ).on("click", lambda: on_card_click(item)):
        with ui.row().classes("w-full items-center justify-between gap-3 no-wrap"):
            # Left Column: Name on top, Title + Category underneath
            with ui.column().classes("gap-2 min-w-0 flex-1"):
                # 1. Name
                with ui.row().classes("w-full items-center gap-2.5 min-w-0"):
                    with ui.element("div").classes(
                        "w-7 h-7 rounded-lg bg-sky-500/15 border border-sky-400/30 "
                        "flex items-center justify-center shrink-0"
                    ):
                        ui.icon("key", size="xs").classes("text-sky-400")

                    ui.label(item["name"]).classes(
                        "text-sm font-bold text-sky-300 tracking-wide truncate"
                    )

                # 2. Title + 3. Category right under Name
                with ui.row().classes("w-full items-center gap-1.5 pl-9"):
                    ui.label(item["title"]).classes(
                        "text-[11px] font-semibold text-amber-300 bg-amber-500/15 "
                        "border border-amber-400/30 px-2 py-0.5 rounded-md"
                    )
                    ui.label(item["category"]).classes(
                        f"text-[11px] font-semibold px-2 py-0.5 rounded-full {badge_classes}"
                    )

            # Far Right: Clickable Chevron Down Icon
            ui.button(
                icon="expand_more",
                on_click=lambda: on_card_click(item),
            ).props("flat round dense color=grey-4").classes("shrink-0")


# --- Test / Preview Runner ---
if __name__ in {"__main__", "__mp_main__"}:
    ui.dark_mode().enable()
    ui.query("body").style("background-color: #11161d;")

    sample_cards = [
        {
            "name": "Alex Work Mail",
            "title": "Gmail",
            "category": "Work",
        },
        {
            "name": "Main Repo",
            "title": "GitHub",
            "category": "Personal",
        },
        {
            "name": "Steam Vault",
            "title": "Gaming Account",
            "category": "Gaming",
        },
        {
            "name": "Main Card",
            "title": "Bank Portal",
            "category": "Banking",
        },
    ]

    with ui.column().classes("w-full items-center p-6 gap-2.5"):
        for sample in sample_cards:
            password_card(sample)

    ui.run(title="CipherPass Card Test")