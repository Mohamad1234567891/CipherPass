"""
This file is part of CipherPass, an open-source password manager that
keeps your passwords in an encrypted SQL database protected by a master
passphrase.

Copyright (c) 2026 Muhammed Bekiroğlu and the CipherPass contributors.

Original CipherPass repository: https://github.com/Mohamad1234567891/CipherPass

Muhammed Bekiroğlu (CipherPass team leader and top contributor) YouTube channel:
    https://www.youtube.com/@ALShajaraComputerScienceInstit

Licensed under the Mozilla Public License 2.0 with Additional Attribution
Terms — see the LICENSE file.
-------------------------------------------------------------------------------------------------------------------------------

SQLite access layer for the vault.

The database runs entirely in memory. It is created from (and exported to) raw
bytes with ``sqlite3.Connection.deserialize`` / ``serialize``, so decrypted
data never touches the disk. All queries use bound parameters.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path

SCHEMA_VERSION = 1
_SCHEMA_SQL = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")

MAX_CATEGORY_LENGTH = 40
MAX_TITLE_LENGTH = 100
MAX_USERNAME_LENGTH = 200
MAX_PASSWORD_LENGTH = 1024

_SUMMARY_COLUMNS = """
    SELECT p.id, p.title, p.username, p.category_id, c.name
      FROM passwords AS p
      JOIN categories AS c ON c.id = p.category_id
"""


# --------------------------------------------------------------------------- #
# Errors
# --------------------------------------------------------------------------- #
class DatabaseError(Exception):
    """Base class for database errors."""


class ValidationError(DatabaseError, ValueError):
    """User input does not satisfy the schema constraints."""


class DuplicateCategoryError(ValidationError):
    """A category with that name already exists."""


class NotFoundError(DatabaseError, LookupError):
    """The requested row does not exist."""


class InvalidDatabaseError(DatabaseError):
    """The decrypted bytes are not a valid CipherPass database."""


# --------------------------------------------------------------------------- #
# Records
# --------------------------------------------------------------------------- #
@dataclass(frozen=True, slots=True)
class Category:
    id: int
    name: str
    password_count: int


@dataclass(frozen=True, slots=True)
class PasswordSummary:
    """What a password card needs. Deliberately excludes the secret."""

    id: int
    title: str
    username: str
    category_id: int
    category_name: str


@dataclass(frozen=True, slots=True)
class PasswordEntry:
    id: int
    title: str
    username: str
    password: str
    category_id: int
    category_name: str
    created_at: str
    updated_at: str


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def _clean(value: str, field: str, max_length: int, *, strip: bool = True) -> str:
    value = (value or "").strip() if strip else (value or "")
    if not value:
        raise ValidationError(f"{field} cannot be empty.")
    if len(value) > max_length:
        raise ValidationError(f"{field} must be at most {max_length} characters.")
    return value


def _like_pattern(text: str) -> str:
    """Escape LIKE wildcards so user input is matched literally."""
    escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def _connect() -> sqlite3.Connection:
    # The connection is only used from the event-loop thread, but the vault may be
    # opened from a worker thread, hence check_same_thread=False.
    return sqlite3.connect(":memory:", check_same_thread=False)


# --------------------------------------------------------------------------- #
# Database
# --------------------------------------------------------------------------- #
class Database:
    """In-memory SQLite database holding categories and passwords."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self._conn = connection
        self._conn.execute("PRAGMA foreign_keys = ON")
        # Overwrite deleted content with zeros so it does not linger in free pages.
        self._conn.execute("PRAGMA secure_delete = ON")

    # ----- lifecycle ------------------------------------------------------- #
    @classmethod
    def create(cls) -> Database:
        """Create a new, empty database."""
        conn = _connect()
        conn.executescript(_SCHEMA_SQL)
        conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
        conn.commit()
        return cls(conn)

    @classmethod
    def from_bytes(cls, data: bytes) -> Database:
        """Load a database previously exported with :meth:`to_bytes`."""
        conn = _connect()
        try:
            conn.deserialize(data)
            version = conn.execute("PRAGMA user_version").fetchone()[0]
            if version != SCHEMA_VERSION:
                raise InvalidDatabaseError(f"Unsupported database version {version}.")
            if conn.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                raise InvalidDatabaseError("Database integrity check failed.")
            # Idempotent: adds any index/trigger missing from older files.
            conn.executescript(_SCHEMA_SQL)
        except sqlite3.DatabaseError as error:
            conn.close()
            raise InvalidDatabaseError("Vault contents are not a valid database.") from error
        except InvalidDatabaseError:
            conn.close()
            raise
        return cls(conn)

    def to_bytes(self) -> bytes:
        """Export the whole database as bytes (to be encrypted)."""
        return self._conn.serialize()

    def close(self) -> None:
        self._conn.close()

    # ----- categories ------------------------------------------------------ #
    def list_categories(self) -> list[Category]:
        rows = self._conn.execute(
            """
            SELECT c.id, c.name, COUNT(p.id)
              FROM categories AS c
              LEFT JOIN passwords AS p ON p.category_id = c.id
             GROUP BY c.id
             ORDER BY c.name COLLATE NOCASE
            """
        ).fetchall()
        return [Category(*row) for row in rows]

    def add_category(self, name: str) -> int:
        name = _clean(name, "Category name", MAX_CATEGORY_LENGTH)
        try:
            with self._conn:
                cursor = self._conn.execute("INSERT INTO categories (name) VALUES (?)", (name,))
        except sqlite3.IntegrityError as error:
            raise self._category_error(name, error) from None
        return int(cursor.lastrowid)

    def rename_category(self, category_id: int, name: str) -> None:
        name = _clean(name, "Category name", MAX_CATEGORY_LENGTH)
        try:
            with self._conn:
                cursor = self._conn.execute(
                    "UPDATE categories SET name = ? WHERE id = ?", (name, category_id)
                )
        except sqlite3.IntegrityError as error:
            raise self._category_error(name, error) from None
        self._require_row(cursor, "Category")

    def delete_category(self, category_id: int) -> None:
        """Delete a category and (through ON DELETE CASCADE) all its passwords."""
        with self._conn:
            cursor = self._conn.execute("DELETE FROM categories WHERE id = ?", (category_id,))
        self._require_row(cursor, "Category")

    # ----- passwords ------------------------------------------------------- #
    def count_passwords(self) -> int:
        return self._conn.execute("SELECT COUNT(*) FROM passwords").fetchone()[0]

    def list_passwords(self, category_id: int | None = None) -> list[PasswordSummary]:
        """All passwords, or only those of ``category_id``, sorted by title."""
        if category_id is None:
            rows = self._conn.execute(
                _SUMMARY_COLUMNS + " ORDER BY p.title COLLATE NOCASE, p.id"
            ).fetchall()
        else:
            rows = self._conn.execute(
                _SUMMARY_COLUMNS + " WHERE p.category_id = ? ORDER BY p.title COLLATE NOCASE, p.id",
                (category_id,),
            ).fetchall()
        return [PasswordSummary(*row) for row in rows]

    def search_passwords(self, text: str) -> list[PasswordSummary]:
        """Search titles and usernames (never passwords) across all categories.

        Titles starting with the search text are listed first.
        """
        text = text.strip()
        if not text:
            return []
        rows = self._conn.execute(
            _SUMMARY_COLUMNS
            + r"""
             WHERE p.title LIKE :pattern ESCAPE '\'
                OR p.username LIKE :pattern ESCAPE '\'
             ORDER BY (p.title LIKE :prefix ESCAPE '\') DESC,
                      p.title COLLATE NOCASE, p.id
            """,
            {"pattern": _like_pattern(text), "prefix": _like_pattern(text)[1:]},
        ).fetchall()
        return [PasswordSummary(*row) for row in rows]

    def get_password(self, password_id: int) -> PasswordEntry:
        row = self._conn.execute(
            """
            SELECT p.id, p.title, p.username, p.password, p.category_id, c.name,
                   p.created_at, p.updated_at
              FROM passwords AS p
              JOIN categories AS c ON c.id = p.category_id
             WHERE p.id = ?
            """,
            (password_id,),
        ).fetchone()
        if row is None:
            raise NotFoundError("Password not found.")
        return PasswordEntry(*row)

    def add_password(self, category_id: int, title: str, username: str, password: str) -> int:
        values = self._clean_password_fields(title, username, password)
        try:
            with self._conn:
                cursor = self._conn.execute(
                    "INSERT INTO passwords (category_id, title, username, password) VALUES (?, ?, ?, ?)",
                    (category_id, *values),
                )
        except sqlite3.IntegrityError:
            raise NotFoundError("The selected category no longer exists.") from None
        return int(cursor.lastrowid)

    def update_password(
        self, password_id: int, category_id: int, title: str, username: str, password: str
    ) -> None:
        values = self._clean_password_fields(title, username, password)
        try:
            with self._conn:
                cursor = self._conn.execute(
                    """
                    UPDATE passwords
                       SET category_id = ?, title = ?, username = ?, password = ?
                     WHERE id = ?
                    """,
                    (category_id, *values, password_id),
                )
        except sqlite3.IntegrityError:
            raise NotFoundError("The selected category no longer exists.") from None
        self._require_row(cursor, "Password")

    def delete_password(self, password_id: int) -> None:
        with self._conn:
            cursor = self._conn.execute("DELETE FROM passwords WHERE id = ?", (password_id,))
        self._require_row(cursor, "Password")

    # ----- internals ------------------------------------------------------- #
    @staticmethod
    def _clean_password_fields(title: str, username: str, password: str) -> tuple[str, str, str]:
        return (
            _clean(title, "Title", MAX_TITLE_LENGTH),
            _clean(username, "Username", MAX_USERNAME_LENGTH),
            # Passwords are stored exactly as typed (spaces may be intentional).
            _clean(password, "Password", MAX_PASSWORD_LENGTH, strip=False),
        )

    @staticmethod
    def _category_error(name: str, error: sqlite3.IntegrityError) -> ValidationError:
        if "UNIQUE" in str(error):
            return DuplicateCategoryError(f'A category named "{name}" already exists.')
        return ValidationError("Invalid category name.")

    @staticmethod
    def _require_row(cursor: sqlite3.Cursor, what: str) -> None:
        if cursor.rowcount == 0:
            raise NotFoundError(f"{what} not found.")
