# CipherPass

A local password manager written in Python. Passwords are kept in an SQLite
database that is encrypted with a master passphrase and stored on disk. The
user interface is a web GUI built with [NiceGUI](https://nicegui.io).

## Features

- Master passphrase protects the whole vault (Argon2id + AES-256-GCM)
- Multiple vaults (e.g. Personal, Work, Family), each its own encrypted file with
  its own passphrase. Create them from the unlock screen or from the vault
  switcher at the top of the sidebar
- Categories in a sidebar, with password counts, rename and delete
- Add, view, edit and delete passwords (title, username, password)
- Search titles and usernames across **all** categories (passwords are never searched)
- One-click copy of usernames and passwords; the clipboard is cleared after 30 seconds
- Built-in strong password generator and strength meter
- Change the master passphrase at any time
- Auto-lock after 5 minutes of inactivity, and a manual "Lock vault" button
- Responsive layout for desktop and mobile screens

## Getting started

Requires Python 3.11 or newer.

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt      # Windows: .venv\Scripts\pip ...
.venv/bin/python src/main.py                    # Windows: .venv\Scripts\python src\main.py
```

The app opens in your browser at <http://127.0.0.1:8080>. On first start you
create your first vault by choosing a name and a master passphrase (at least
10 characters). Later you pick the vault to unlock from a list, or create
another one.
**There is no way to recover the passwords if the passphrase is forgotten.**

Each vault is one file, `<vault name>.cpv`, in a per-user folder:

| OS      | Location                                            |
|---------|-----------------------------------------------------|
| Linux   | `~/.local/share/CipherPass/vaults/`                 |
| macOS   | `~/Library/Application Support/CipherPass/vaults/`  |
| Windows | `%APPDATA%\CipherPass\vaults\`                     |

A vault created by an earlier single-vault version (`CipherPass/vault.cpv`) is
moved into this folder as "My Vault" the first time the app starts.

### Configuration (environment variables)

| Variable                     | Default | Meaning                                  |
|------------------------------|---------|------------------------------------------|
| `CIPHERPASS_VAULT_DIR`       | see above | Folder holding the vault files       |
| `CIPHERPASS_PORT`            | `8080`  | Port of the local web server             |
| `CIPHERPASS_AUTO_LOCK`       | `300`   | Seconds of inactivity before locking     |
| `CIPHERPASS_CLIPBOARD_CLEAR` | `30`    | Seconds before a copied password is cleared (0 = never) |
| `CIPHERPASS_NO_BROWSER`      | unset   | Set to anything to not open a browser    |

## Project structure

```
src/
├── main.py                  Entry point (starts the web server)
├── app.py                   Page controller: connects the GUI to the vault
├── Core/                    Application logic (no UI code)
│   ├── config.py            Settings and vault location
│   ├── vault.py             Unlock / save / lock lifecycle, shared sessions,
│   │                        registry of multiple vaults
│   ├── passwords.py         Password generator and strength estimate
│   ├── Encryption/
│   │   └── cipher.py        Argon2id key derivation, AES-256-GCM file format
│   └── DataBase/
│       ├── schema.sql       Tables, index and trigger
│       └── database.py      SQL queries (categories, passwords, search)
└── GUI/                     NiceGUI components
    ├── theme.py             Colours, shared widgets
    ├── styles/cipherpass.css
    ├── unlock_screen.py     Create / unlock vault screen
    ├── sidebar.py           Category sidebar
    ├── action_buttons.py    "Add Category" / "Add Password"
    ├── password_card.py     Password card
    ├── panel.py             Add/edit password and category dialog
    ├── password_details.py  Password details dialog
    ├── change_passphrase.py Change passphrase dialog
    └── confirm_dialog.py    Confirmation dialog
requirements.txt             Python dependencies
LICENSE                      MPL-2.0 + Additional Attribution Terms
```

## Database

The database has two tables (see `src/Core/DataBase/schema.sql`):

- **categories** (`id`, `name` UNIQUE case-insensitive, `created_at`)
- **passwords** (`id`, `category_id` → categories ON DELETE CASCADE, `title`,
  `username`, `password`, `created_at`, `updated_at`)

`CHECK` constraints enforce non-empty values and maximum lengths. An index on
`(category_id, title)` speeds up category listings and a trigger keeps
`updated_at` current. Every query uses bound parameters, so SQL injection is
not possible, and `LIKE` wildcards in search text are escaped.

## Security design

1. **Key derivation:** the passphrase is turned into a 256-bit key with
   **Argon2id** (256 MiB memory, 4 passes, random 16-byte salt). Each guess
   costs an attacker a lot of time and memory, which makes brute force on
   GPUs impractical.
2. **Encryption:** the whole SQLite database is encrypted with **AES-256-GCM**
   using a fresh random nonce on every save. GCM also authenticates the data:
   any change to the file, including its header, is detected and rejected.
3. **No plaintext on disk:** the database is decrypted directly into memory
   (`sqlite3` `deserialize`) and never written unencrypted. Saves are atomic
   (write to a temporary file, `fsync`, then rename) and the file is readable
   only by its owner (`0600`).
4. **Local only:** the server listens on `127.0.0.1`, so it can't be reached
   from the network. Every browser tab has to enter the passphrase before it
   gets any data. Failed attempts are slowed down more after each failure.
   Each vault has its own salt, key and passphrase; unlocking one vault gives
   no access to another. Vault names are file names, so they are visible on
   disk, while everything inside a vault is encrypted.
5. **Minimal exposure:** passwords are sent to the browser only when the user
   reveals or copies them, and are removed from the page when the dialog closes.

Limitations: Python can't reliably wipe secrets from memory, so while the
vault is unlocked, malware running as your user could read them. The
clipboard can only be cleared while the CipherPass tab still has focus. Your
security depends on the strength of your passphrase, so use several random
words.

## License

CipherPass is licensed under the **Mozilla Public License 2.0** together with the **Additional Attribution Terms** set out in the [`LICENSE`](LICENSE) file. In short: you may use, modify, and distribute CipherPass — including in commercial products — but changes to CipherPass's own files must be shared under the same license, and any software built on CipherPass must display the following credit:

> **Built on the open-source CipherPass project — Copyright (c) 2026 Muhammed Bekiroğlu and the CipherPass contributors.**
>
> **Original CipherPass repository:** [https://github.com/Mohamad1234567891/CipherPass](https://github.com/Mohamad1234567891/CipherPass)
>
> **Muhammed Bekiroğlu (CipherPass team leader and top contributor) YouTube channel:** [https://www.youtube.com/@ALShajaraComputerScienceInstit](https://www.youtube.com/@ALShajaraComputerScienceInstit)

See the [`LICENSE`](LICENSE) file for the full terms, including where these credits must appear (every README/documentation file, a credits or about screen in GUIs, and on every run of CLI applications) and how they apply to modified CipherPass files.
