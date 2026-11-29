from nicegui import ui
from sidebar import create_sidebar


def handle_category_selection(category_name):
    ui.notify(f"Selected: {category_name}")


test_categories = [
    "All Items",
    "Social Media",
    "Banking",
    "Work",
    "Gaming",
    "Education",
    "Shopping",
    "Entertainment",
    "Travel",
    "Personal",
    "Empty Category",
]

create_sidebar(
    handle_category_selection,
    categories=test_categories
)

ui.run(
    title="CipherPass - Sidebar Test",
    host="127.0.0.1",
    port=8090
)