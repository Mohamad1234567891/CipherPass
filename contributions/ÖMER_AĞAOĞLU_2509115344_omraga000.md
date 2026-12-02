# Contribution Report — Ömer Ağaoğlu

**Student Name:** ÖMER AĞAOĞLU  
**Student ID:** 2509115344  
**GitHub Username:** [omraga000](https://github.com/omraga000)  
**Project:** CipherPass  
**Role:** **UI Contributor** — Password Card Component (`src/GUI/password_card.py`) & Card Styling (`src/GUI/styles/cipherpass.css`)

---

## Overview

As a UI contributor on **CipherPass**, an open-source password manager built with Python, NiceGUI, and custom CSS, I was responsible for building and refining the **password entry card component** (`src/GUI/password_card.py`) and its visual styling (`src/GUI/styles/cipherpass.css`).

The card component I worked on displays each vault entry's summary details (`title`, `username`, and `category`) in a clean, accessible layout while ensuring **the secret password itself is never part of the card** and is only fetched from the database when the user explicitly opens or copies it.

---

## 1. Password Card Component — `src/GUI/password_card.py`

I implemented and structured the `password_card` component to render individual password entries and connect user interactions cleanly to the application's callbacks:

- **Typed data & callback contract:** Accepts a `PasswordSummary` record (`entry.title`, `entry.username`, `entry.category_name`) along with keyword-only callbacks (`on_open`, `on_copy_username`, `on_copy_password`) so UI presentation remains decoupled from database and vault logic.
- **Accessible clickable card container:** Creates a `div` element with the `cp-card` class and accessibility properties (`tabindex=0` and `role=button`), binding both mouse clicks (`click`) and keyboard `Enter` (`keydown.enter`) to `on_open(entry)`.
- **Card content structure:**
  - **Avatar / Category Icon:** Renders the entry's visual badge via `avatar(entry.title, entry.category_name)` from `theme.py`.
  - **Card Body (`cp-card-body`):** Displays the entry title (`cp-card-title`), username (`cp-card-username`), and category pill (`category_badge(entry.category_name)`).
- **Quick copy action buttons (`cp-card-actions`):**
  - **"Copy username" (`person` icon):** Calls `on_copy_username(entry)` with `stop=True`.
  - **"Copy password" (`content_copy` icon):** Calls `on_copy_password(entry)` with `stop=True`.
  - Using `stop=True` prevents click propagation to the parent card container so copying credentials never triggers `on_open(entry)` by mistake.
- **Layout & interaction prototyping:** Explored card layout variations (stacking/aligning title and category metadata, category badge color mappings, and right-aligned action/expand controls) during component iteration.

---

## 2. Card & Grid Styling — `src/GUI/styles/cipherpass.css`

I worked on the CSS styling rules that control the layout, responsiveness, states, and visual polish of the password cards:

- **Responsive card grid (`.cp-grid`):** Arranges cards using CSS Grid (`repeat(auto-fill, minmax(280px, 1fr))` with `12px` gap) so entries adapt cleanly across different window widths.
- **Card container & transitions (`.cp-card`):** Uses Flexbox (`align-items: center`, `gap: 14px`) and theme CSS variables (`--cp-surface`, `--cp-border`, `--cp-radius`, `--cp-ease`) for consistent padding, borders, and smooth transitions.
- **Hover & keyboard focus states (`.cp-card:hover`, `.cp-card:focus-visible`):** Provides clear visual feedback with elevated surface shading (`--cp-surface-2`), subtle lift (`translateY(-2px)`), drop shadow (`--cp-shadow`), and accent border highlighting (`--cp-accent`) for keyboard navigation.
- **Single-line text truncation (`.cp-card-body`, `.cp-card-title`, `.cp-card-username`):** Uses `flex: 1` and `min-width: 0` with `overflow: hidden; white-space: nowrap; text-overflow: ellipsis` so long titles or usernames truncate cleanly without breaking card layout.
- **Action button reveal & touch support (`.cp-card-actions`, `@media (hover: none)`):** Keeps quick-copy buttons hidden until card hover or `:focus-within` on desktop, while keeping them always visible on touch/non-hover screens.
- **Category-tinted avatars & badges (`.cp-avatar`, `.cp-avatar-lg`, `.cp-badge`, `@keyframes cp-fade-in`):** Applies dynamic per-category colors via `--cp-tint` and `color-mix(...)` for subtle tinted backgrounds, borders, and pill badges.

---

## Summary

- Built and structured the `password_card` UI component in `src/GUI/password_card.py` for `PasswordSummary` entries without exposing secret passwords on the card.
- Implemented mouse click and keyboard `Enter` card opening alongside isolated quick-copy action buttons (`stop=True`) for usernames and passwords.
- Styled the responsive card grid, hover/focus states, text truncation, touch-friendly action controls, and category-tinted avatars/badges in `src/GUI/styles/cipherpass.css`.

---

*This report describes the UI work I performed on the password card component and its styling during the development of CipherPass.*