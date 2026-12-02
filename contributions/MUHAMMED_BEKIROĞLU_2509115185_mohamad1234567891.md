# Contribution Report — Muhammed Bekiroğlu

**Student Name:** MUHAMMED BEKİROĞLU  
**Student ID:** 2509115185  
**GitHub Username:** [mohamad1234567891](https://github.com/mohamad1234567891)  
**Project:** CipherPass  
**Role:** **Team Leader** — Core Logic, Database Design & SQL, Encryption & Security Architecture

---

## Overview

As the team leader of CipherPass, I was responsible for organizing the team, distributing work according to each member's capabilities, and supporting teammates whenever they needed help. On the technical side, I designed and implemented **the entire application logic** of CipherPass: the **relational database and its SQL schema**, the **data-access layer and every SQL query**, the **encryption and key-derivation system**, the **vault lifecycle** (create, unlock, save, lock), the **multi-vault system**, the **password generator and strength estimator**, the application configuration, and the **controller that connects the user interface to the database**.

The core I built is what makes CipherPass a real password manager: every password is stored in a properly designed SQL database, retrieved and searched with SQL queries, and the whole database is protected on disk with industry-standard, authenticated encryption that can only be opened with the user's master passphrase.

---

## 1. Project Leadership & Architecture

- **Organized the team and distributed the work** among members according to each member's strengths and capabilities.
- **Set up the project** — the repository, the folder structure and the dependencies (`requirements.txt`).
- **Designed the overall architecture** — a strict separation between the application logic (`src/Core/`, which contains no UI code) and the user interface (`src/GUI/`), with a single controller (`src/app.py`) connecting the two.
- **Mentored and supported teammates** — explaining the core API, helping them debug, and reviewing their work before it was merged.

---

## 2. Database Design & SQL — `src/Core/DataBase/`

The database is the heart of the project. I designed the schema and wrote every SQL query the application runs.

### `schema.sql` — the relational schema
- **`categories`** table (`id`, `name`, `created_at`) — category names are `UNIQUE` and compared **case-insensitively** (`COLLATE NOCASE`), so "Work" and "work" can never both exist.
- **`passwords`** table (`id`, `category_id`, `title`, `username`, `password`, `created_at`, `updated_at`) with a **foreign key** to `categories` using **`ON DELETE CASCADE`**, so deleting a category automatically and consistently deletes all of its passwords.
- **`CHECK` constraints** enforce data integrity at the database level: no empty or whitespace-only values, and maximum lengths for every column.
- **Index** `idx_passwords_category_title` on `(category_id, title COLLATE NOCASE)` to speed up the most frequent query — listing a category sorted by title.
- **Trigger** `trg_passwords_updated_at` that keeps the `updated_at` timestamp current automatically whenever an entry is edited.
- Schema versioning through `PRAGMA user_version`, with idempotent `CREATE ... IF NOT EXISTS` statements so older databases are upgraded safely.

### `database.py` — the SQL data-access layer
- A `Database` class that exposes the complete **CRUD** functionality used by the application:
  - **Categories:** list (with a `LEFT JOIN` + `GROUP BY` + `COUNT` that returns each category together with its number of passwords), add, rename, delete.
  - **Passwords:** list all or by category (`JOIN` with `categories`, sorted by title), get one entry, add, update, delete, and count.
  - **Search:** a `LIKE`-based search over titles and usernames **across all categories**, with results whose title *starts with* the search text ranked first. Passwords themselves are deliberately **never** searched.
- **SQL-injection safe by design:** every query uses **bound parameters**, and `LIKE` wildcards (`%`, `_`, `\`) in the user's search text are escaped so input is always matched literally.
- **Transactions** (`with connection:`) around every write, so each change is applied completely or not at all.
- `PRAGMA foreign_keys = ON` to enforce referential integrity, and `PRAGMA secure_delete = ON` so deleted data is overwritten with zeros instead of lingering in free database pages.
- **Input validation** before data reaches SQL, plus translation of low-level `sqlite3` errors into clear, typed application errors (`ValidationError`, `DuplicateCategoryError`, `NotFoundError`, `InvalidDatabaseError`) that the interface can show to the user.
- Typed, immutable record classes (`Category`, `PasswordSummary`, `PasswordEntry`). `PasswordSummary`, used for the password cards, **intentionally excludes the secret**, so passwords are only read from the database when the user actually views or copies them.
- **In-memory database:** the SQLite database is loaded from and exported to raw bytes with `sqlite3` `deserialize` / `serialize`, so **decrypted data never touches the disk**. On load, the database's version and integrity (`PRAGMA quick_check`) are verified.

---

## 3. Encryption & Key Derivation — `src/Core/Encryption/cipher.py`

I designed the vault's cryptography and its binary file format.

- **Key derivation with Argon2id** — the winner of the Password Hashing Competition. The master passphrase is stretched into a 256-bit key using **256 MiB of memory and 4 passes** with a random 16-byte salt, making brute-force attacks on GPUs/ASICs extremely expensive.
- **Unicode normalization (NFC)** of the passphrase, so the same passphrase typed on different systems always produces the same key.
- **Authenticated encryption with AES-256-GCM**, using a fresh random nonce on every save. GCM provides both confidentiality and integrity: any modified byte in the file is detected and rejected.
- **Custom vault file format** with a versioned header (magic bytes, format version, Argon2id parameters, salt, nonce). The **entire header is authenticated** as GCM associated data, so tampering with the salt, nonce or key-derivation parameters is also detected.
- **Defensive header parsing** — the key-derivation parameters read from a file are checked against safe bounds, so a crafted file cannot make the application allocate absurd amounts of memory or run forever.
- Clear error hierarchy (`CipherError`, `InvalidVaultFormat`, `DecryptionError`) that distinguishes "not a vault file" from "wrong passphrase or damaged file".
- All randomness comes from Python's cryptographically secure `secrets` module.

---

## 4. Vault Lifecycle & Session Management — `src/Core/vault.py`

This module ties the passphrase, the encrypted file and the SQL database together.

### `Vault` — one unlocked vault
- **Create / Unlock:** reads the file, derives the key, decrypts the data and loads it straight into the in-memory SQL database. The heavy cryptographic work runs in background threads so the application stays responsive.
- **Save:** after every change, the database is serialized, re-encrypted with a new nonce and written back. Saves are serialized with an `asyncio` lock so the newest state is always written last.
- **Atomic, crash-safe writes:** the file is written to a temporary file, flushed with `fsync`, and then atomically renamed over the old one (including an `fsync` of the directory). The vault file is always either the complete old version or the complete new version — never a half-written one — and is created readable **only by its owner** (`0600`).
- **Change passphrase:** verifies the current passphrase, re-keys the vault with a **new random salt**, and safely rolls back if saving fails.
- **Constant-time passphrase verification** (`hmac.compare_digest`) to avoid timing attacks.
- **Lock:** drops the decrypted database and the key from memory.

### `VaultManager` — secure sharing between browser tabs
- Shares a single unlocked vault between browser tabs while still requiring **every tab to prove it knows the passphrase** before receiving any data.
- **Brute-force protection:** unlock attempts are serialized, and each failed attempt is followed by an **exponentially growing delay** (up to 10 seconds).
- Notifies other open tabs when data changes so they refresh automatically, supports **"lock all"**, and locks the vault automatically once the last tab is closed.

### `VaultRegistry` — multiple vaults
- Support for **multiple independent vaults** (e.g. Personal, Work, Family), each its own encrypted `.cpv` file with **its own salt, key and passphrase** — unlocking one vault gives no access to another.
- **Vault-name validation** (allowed characters, length, and names reserved by Windows), since a vault's name becomes its file name; this also prevents path-traversal attacks.
- Listing vaults, case-insensitive lookup, pre-selection of the most recently used vault, and **automatic migration** of vaults created by the earlier single-vault version.

---

## 5. Password Generator & Strength Estimation — `src/Core/passwords.py`

- **Strong password generator** built on the cryptographically secure `secrets` module. Every generated password is guaranteed to contain lowercase letters, uppercase letters, digits and symbols, and characters that are easy to confuse (`l`/`1`/`I`, `O`/`0`) are excluded.
- **Entropy-based strength estimator** that calculates the password's bits of entropy from its character pool and length and rates it from *Very weak* to *Very strong*, while penalizing repeated characters so passwords like `aaaaaaaaaa` are not mistaken for strong ones.

---

## 6. Configuration & Application Entry Point

- **`src/Core/config.py`** — the application-wide settings: the per-user, OS-specific vault directory (Linux, macOS and Windows), the server binding to `127.0.0.1` only (so the vault can **never be reached from the network**), the minimum passphrase length, the auto-lock and clipboard-clearing timeouts, and environment-variable overrides for every setting.
- **`src/main.py`** — the entry point that creates the vault registry, runs the legacy-vault migration, and starts the local web server.

---

## 7. Application Controller — `src/app.py`

I wrote the controller that connects the user interface to the core logic and the database:

- Shows the unlock/create screen first and **only reads data from the database after the passphrase has been verified** for that browser tab.
- Connects every user action (add, edit, delete, rename, search, change passphrase) to the corresponding database operation, followed by encryption and saving of the vault.
- **Auto-lock** after 5 minutes of inactivity and a manual **"Lock vault"** action.
- **Clipboard protection:** copied passwords are automatically cleared from the clipboard after 30 seconds.
- **Minimal exposure of secrets:** passwords are sent to the browser only when the user reveals or copies them.
- Translates database and vault errors into clear, user-friendly messages.

---

## 8. Supporting Contributions to the User Interface

My contribution to the interface itself was limited; my work there focused on integrating it with the core logic — connecting the interface components to the database and vault, and adding the vault picker, the "create vault" option and the vault switcher required by the multi-vault system.

---

## 9. Documentation & Licensing

- Wrote the project documentation (`README.md`): setup instructions, project structure, configuration options, the database design and the full security design, including its known limitations.
- Prepared the project `LICENSE` and added the license and attribution headers to every source file.

---

## Summary

- Designed the **SQL database schema** (tables, constraints, foreign keys with cascading delete, index, trigger) and wrote **every SQL query** in the application.
- Built the **encryption system** (Argon2id + AES-256-GCM) and the authenticated vault file format.
- Implemented the **vault lifecycle**, crash-safe saving, passphrase changes, brute-force protection and **multi-vault** support.
- Implemented the **password generator** and **strength estimator**, the configuration, the entry point and the **controller connecting the interface to the database**.
- Led the team, set up the project and its architecture, and wrote the documentation.

---

*This report describes the work I personally performed and led during the development of CipherPass.*
