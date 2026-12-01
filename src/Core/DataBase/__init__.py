"""In-memory SQLite database that stores categories and passwords."""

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
