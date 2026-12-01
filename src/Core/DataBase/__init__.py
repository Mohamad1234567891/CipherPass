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

In-memory SQLite database that stores categories and passwords.
"""

from .database import (
    MAX_CATEGORY_LENGTH,
    MAX_PASSWORD_LENGTH,
    MAX_TITLE_LENGTH,
    MAX_USERNAME_LENGTH,
    Category,
    Database,
    DatabaseError,
    DuplicateCategoryError,
    InvalidDatabaseError,
    NotFoundError,
    PasswordEntry,
    PasswordSummary,
    ValidationError,
)

__all__ = [
    "MAX_CATEGORY_LENGTH",
    "MAX_PASSWORD_LENGTH",
    "MAX_TITLE_LENGTH",
    "MAX_USERNAME_LENGTH",
    "Category",
    "Database",
    "DatabaseError",
    "DuplicateCategoryError",
    "InvalidDatabaseError",
    "NotFoundError",
    "PasswordEntry",
    "PasswordSummary",
    "ValidationError",
]
