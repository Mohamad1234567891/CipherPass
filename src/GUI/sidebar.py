
from nicegui import ui


CATEGORIES = [
    "All Items",
    "Social Media",
    "Banking",
    "Work",
    "Gaming",
]

CATEGORY_ICONS = {
    "All Items": "grid_view",
    "Social Media": "share",
    "Banking": "account_balance",
    "Work": "work",
    "Gaming": "sports_esports",
}


def create_sidebar(on_category_selected, categories=None):

    if categories is None:
        categories = CATEGORIES

    categories = list(dict.fromkeys(categories))
    categories = ["All Items"] + [
        name for name in categories if name != "All Items"
    ]

    selected_category = {"name": "All Items"}
    category_buttons = {}

    with ui.left_drawer(value=None).props(
        "width=250 bordered"
    ).classes("bg-[#151518] text-white") as drawer:

        # Main sidebar layout
        with ui.column().classes(
            "w-full h-full no-wrap gap-0"
        ):

            # Brand section
            with ui.row().classes(
                "items-center gap-3 px-4 py-5 w-full"
            ):
                ui.icon("shield", size="30px").classes(
                    "text-[#9675FF]"
                )

                with ui.column().classes("gap-0"):
                    ui.label("CipherPass").classes(
                        "text-lg font-bold text-white"
                    )
                    ui.label("PASSWORD MANAGER").classes(
                        "text-[9px] tracking-widest "
                        "text-gray-500"
                    )

            ui.separator().classes("bg-[#303036]")

            # Categories section
            with ui.column().classes(
                "w-full px-3 pt-6 gap-2"
            ):

                ui.label("YOUR VAULT").classes(
                    "text-[10px] font-bold tracking-widest "
                    "text-gray-500 px-2 pb-2"
                )

                def update_selection():
                    for name, button in category_buttons.items():
                        if name == selected_category["name"]:
                            button.classes(
                                add="bg-[#302B3C] text-[#C4B5FD]"
                            )
                        else:
                            button.classes(
                                remove="bg-[#302B3C] text-[#C4B5FD]"
                            )

                async def select_category(name):
                    selected_category["name"] = name
                    update_selection()

                    on_category_selected(name)

                    is_mobile = await ui.run_javascript(
                        "window.innerWidth < 1024"
                    )

                    if is_mobile:
                        drawer.hide()

                for category in categories:

                    button = ui.button(
                        category,
                        icon=CATEGORY_ICONS.get(
                            category, "folder"
                        ),
                        on_click=lambda name=category:
                            select_category(name),
                    ).props(
                        "flat no-caps"
                    ).classes(
                        "w-full justify-start text-left "
                        "text-gray-300 rounded-md px-3 py-3 "
                        "text-sm hover:bg-[#25252B]"
                    )

                    category_buttons[category] = button

                update_selection()

            ui.space()

            # Sidebar footer
            ui.separator().classes("bg-[#303036]")

            with ui.row().classes(
                "items-center gap-2 px-5 py-4 w-full"
            ):
                ui.icon(
                    "shield",
                    size="18px"
                ).classes("text-[#9675FF]")

                ui.label("CipherPass Vault").classes(
                    "text-xs text-gray-400"
                )

    # Mobile menu button
    ui.button(
        icon="menu",
        on_click=drawer.toggle
    ).props("flat round").classes(
        "lg:hidden fixed top-4 left-4 z-50 "
        "bg-[#25232F] text-white"
    )
