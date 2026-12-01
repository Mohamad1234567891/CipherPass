-- This file is part of CipherPass, an open-source password manager that
-- keeps your passwords in an encrypted SQL database protected by a master
-- passphrase.
--
-- Copyright (c) 2026 Muhammed Bekiroğlu and the CipherPass contributors.
--
-- Original CipherPass repository: https://github.com/Mohamad1234567891/CipherPass
--
-- Muhammed Bekiroğlu (CipherPass team leader and top contributor) YouTube channel:
--     https://www.youtube.com/@ALShajaraComputerScienceInstit
--
-- Licensed under the Mozilla Public License 2.0 with Additional Attribution
-- Terms — see the LICENSE file.
-- ----------------------------------------------------------------------------

-- CipherPass vault schema (SQLite).
-- The database only ever lives in memory; on disk it is stored encrypted.

CREATE TABLE IF NOT EXISTS categories (
    id          INTEGER PRIMARY KEY,
    name        TEXT    NOT NULL UNIQUE COLLATE NOCASE
                        CHECK (length(trim(name)) BETWEEN 1 AND 40),
    created_at  TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE TABLE IF NOT EXISTS passwords (
    id          INTEGER PRIMARY KEY,
    category_id INTEGER NOT NULL
                        REFERENCES categories (id) ON DELETE CASCADE,
    title       TEXT    NOT NULL CHECK (length(trim(title)) BETWEEN 1 AND 100),
    username    TEXT    NOT NULL CHECK (length(trim(username)) BETWEEN 1 AND 200),
    password    TEXT    NOT NULL CHECK (length(password) BETWEEN 1 AND 1024),
    created_at  TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    updated_at  TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

-- Listing a category sorted by title is the most common query.
CREATE INDEX IF NOT EXISTS idx_passwords_category_title
    ON passwords (category_id, title COLLATE NOCASE);

-- Keep updated_at current whenever an entry is edited.
CREATE TRIGGER IF NOT EXISTS trg_passwords_updated_at
AFTER UPDATE OF category_id, title, username, password ON passwords
FOR EACH ROW
BEGIN
    UPDATE passwords
       SET updated_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now')
     WHERE id = NEW.id;
END;
