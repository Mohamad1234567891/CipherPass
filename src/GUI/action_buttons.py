from nicegui import ui


def OnClick(button_name: str):
    print(f"{button_name} button clicked")


def create_action_buttons(on_click=OnClick):
    """
    Renders the two action buttons:
      - "Add Category"
      - "Add Password"
    Each one calls on_click with its own name, so the same function
    can tell which button was pressed.
    """
    with ui.row().classes("items-center gap-3"):

        ui.button(
            "Add Category",
            icon="create_new_folder",
            on_click=lambda: on_click("Add Category"),
        ).props("no-caps unelevated").classes(
            "bg-[#25252B] text-[#C4B5FD] border border-[#9675FF]/40 "
            "rounded-lg px-4 py-2 text-sm font-semibold"
        )

        ui.button(
            "Add Password",
            icon="add",
            on_click=lambda: on_click("Add Password"),
        ).props("no-caps unelevated").classes(
            "bg-[#9675FF] text-white "
            "rounded-lg px-4 py-2 text-sm font-semibold"
        )


if __name__ in {"__main__", "__mp_main__"}:
    ui.dark_mode().enable()
    ui.query("body").style("background-color: #11161d;")

    with ui.column().classes("w-full items-center p-6"):
        create_action_buttons()

    ui.run(title="CipherPass - Action Buttons Test", port=8091)
