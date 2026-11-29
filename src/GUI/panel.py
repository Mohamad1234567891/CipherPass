
from pathlib import Path
from inspect import isawaitable
from typing import Callable, Optional

from nicegui import ui


class Panel:

    def __init__(
        self,
        on_save_password: Optional[Callable] = None,
        on_save_category: Optional[Callable] = None
    ):

        self.on_save_password = on_save_password
        self.on_save_category = on_save_category

        self.password_visible = False

        # Load CSS
        css_path = Path(__file__).with_name("panel.css")

        if css_path.exists():
            ui.add_head_html(
                f"<style>{css_path.read_text(encoding='utf-8')}</style>"
            )

        # Create dialog
        self.dialog = ui.dialog()

        with self.dialog:
            with ui.card().classes("cipher-panel"):

                # Panel header
                with ui.row().classes("panel-header"):
                    self.heading = ui.label("Add Password").classes(
                        "panel-title"
                    )

                    ui.space()

                    ui.button(
                        icon="close",
                        on_click=self.close_panel
                    ).props("flat round dense").classes("close-button")

                # Password form
                self.password_section = ui.column().classes(
                    "panel-form w-full"
                )

                with self.password_section:
                    self.title_input = ui.input(
                        "Title",
                        placeholder="e.g. Instagram"
                    ).props("autocomplete=off").classes("panel-input w-full")

                    self.username_input = ui.input(
                        "Username",
                    ).props("autocomplete=off").classes("panel-input w-full")

                    with ui.row().classes("password-row w-full"):
                        self.password_input = ui.input(
                            "Password",
                            placeholder="Enter password"
                      ).props("type=password autocomplete=new-password").classes(
                       "panel-input password-field"
                    )

                        self.eye_button = ui.button(
                            icon="visibility",
                            on_click=self.toggle_password
                        ).props("flat round").classes("eye-button")

                    with ui.row().classes("panel-actions w-full"):
                        ui.button(
                            "Close",
                            on_click=self.close_panel
                        ).classes("cancel-button")

                        ui.button(
                            "Save",
                            on_click=self.save_password
                        ).classes("save-button")

                # Category form
                self.category_section = ui.column().classes(
                    "panel-form w-full"
                )

                with self.category_section:
                    self.category_input = ui.input(
                        "Category Name",
                        placeholder="e.g. Banking, Emails, Gaming"
                    ).classes("panel-input w-full")

                    with ui.row().classes("panel-actions w-full"):
                        ui.button(
                            "Close",
                            on_click=self.close_panel
                        ).classes("cancel-button")

                        ui.button(
                            "Save",
                            on_click=self.save_category
                        ).classes("save-button")

        # Start with password mode
        self.set_panel_type("password")

    def open_panel(self, panel_type="password"):

        self.set_panel_type(panel_type)
        self.dialog.open()

        if panel_type == "password":
            self.title_input.set_value("")
            self.username_input.set_value("")
            self.password_input.set_value("")

        elif panel_type == "category":
            self.category_input.set_value("")

    def close_panel(self):
        self.dialog.close()

    def set_panel_type(self, panel_type):

        # Reset password visibility whenever the mode changes
        self.password_visible = False
        self.password_input.props("type=password")
        self.eye_button.props("icon=visibility")

        if panel_type == "password":
            self.heading.set_text("Add Password")

            self.password_section.set_visibility(True)
            self.category_section.set_visibility(False)

        elif panel_type == "category":
            self.heading.set_text("Add Category")

            self.password_section.set_visibility(False)
            self.category_section.set_visibility(True)

        else:
            raise ValueError(
                "Panel type must be 'password' or 'category'"
            )

    def toggle_password(self):

        self.password_visible = not self.password_visible

        if self.password_visible:
            self.password_input.props("type=text")
            self.eye_button.props("icon=visibility_off")
        else:
            self.password_input.props("type=password")
            self.eye_button.props("icon=visibility")

    async def save_password(self):

        title = self.title_input.value or ""
        username = self.username_input.value or ""
        password = self.password_input.value or ""


        if not title.strip() or not username.strip() or not password:
            ui.notify(
                "Please fill in all fields.",
                type="warning"
            )
            return

        if self.on_save_password is None:
            ui.notify(
                "Password is valid, but the backend callback is not connected yet.",
                type="info"
            )
            return

        data = {
            "title": title.strip(),
            "username": username.strip(),
            "password": password
        }

        try:
            result = self.on_save_password(data)

            if isawaitable(result):
                await result

            ui.notify("Password saved successfully!", type="positive")

            # Clear password form
            self.title_input.set_value("")
            self.username_input.set_value("")
            self.password_input.set_value("")

            self.close_panel()

        except Exception as error:
            ui.notify(f"Could not save password: {error}", type="negative")

    async def save_category(self):

        category_name = self.category_input.value or ""

        if not category_name.strip():
            ui.notify(
                "Please enter a category name.",
                type="warning"
            )
            return

        if self.on_save_category is None:
            ui.notify(
                "Category is valid, but the backend callback is not connected yet.",
                type="info"
            )
            return

        data = {
            "name": category_name.strip()
        }

        try:
            result = self.on_save_category(data)

            if isawaitable(result):
                await result

            ui.notify("Category saved successfully!", type="positive")

            # Clear category form
            self.category_input.set_value("")

            self.close_panel()

        except Exception as error:
            ui.notify(f"Could not save category: {error}", type="negative")
