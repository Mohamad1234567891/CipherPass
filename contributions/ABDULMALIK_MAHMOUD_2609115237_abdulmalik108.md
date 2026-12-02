# Contribution Report — Abdulmalik Mahmoud

**Student Name:** ABDULMALIK MAHMOUD  
**Student ID:** 2609115237  
**GitHub Username:** [abdulmalik108](https://github.com/abdulmalik108)  
**Project:** CipherPass  
**Role:** **Team Member** — User Interface (Action Buttons)

---

## Overview

My task in CipherPass was to build the two main action buttons of the interface, **"Add Category"** and **"Add Password"**, and connect them to a Python function called `OnClick`. As the team leader planned, my part covered only the buttons themselves. The panel that opens after a click, and everything behind it, belonged to other team members.

---

## 1. Action Buttons — `src/GUI/action_buttons.py`

I created a new interface module for the two buttons, following the same structure as the other GUI components (`sidebar.py`, `password_card.py`, `panel.py`).

- **`create_action_buttons(on_click=OnClick)`**: renders the "Add Category" and "Add Password" buttons side by side using NiceGUI.
  - Each button has its own icon (`create_new_folder` and `add`).
  - The styling uses the same purple colours as the sidebar, so the buttons fit the rest of the app.
  - "Add Password" is the filled, main button and "Add Category" is the outlined, secondary one, so the more common action stands out.
- **`OnClick(button_name)`**: the click handler the team leader asked for. Both buttons call this single function and pass in their own name, so it knows which button was pressed. For now it prints a confirmation (e.g. `Add Category button clicked`) to show that the buttons work.
- **Easy to integrate**: the click function is a parameter, so the team leader can connect the buttons to the panel without changing my code, for example:
  ```python
  create_action_buttons(on_click=my_handler)
  ```

---

## 2. Testing

- Added a **test runner** at the bottom of the file (`python action_buttons.py`) that shows the buttons on their own page, the same way `password_card.py` can be tested on its own.
- Tested both buttons and confirmed that each click calls `OnClick` and prints the correct message in the terminal.

---

*This report describes the work I personally performed during the development of CipherPass.*
