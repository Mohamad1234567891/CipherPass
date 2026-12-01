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

The encrypted vault: ties the passphrase, the encrypted file and the database together.

Lifecycle
---------
1. **Unlock** – the vault file is read, the key is derived from the passphrase
   (Argon2id) and the file is decrypted (AES-256-GCM) straight into an
   in-memory SQLite database.
2. **Use** – every change is written back immediately: the database is
   serialised, re-encrypted with a fresh nonce and atomically replaces the file.
3. **Lock** – the database and key are dropped from memory.

``VaultManager`` shares one unlocked vault between browser tabs. Every tab must
prove it knows the passphrase; the vault is locked when the last tab goes away.
"""

from __future__ import annotations

import asyncio
import hmac
import os
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from .DataBase import Database, InvalidDatabaseError
from .Encryption import CipherError, DecryptionError, KdfParams, decrypt, encrypt, read_params


class VaultError(Exception):
    """Base class for vault errors."""


class WrongPassphraseError(VaultError):
    """The passphrase does not unlock the vault."""


class VaultCorruptedError(VaultError):
    """The vault file exists but cannot be read."""


class VaultExistsError(VaultError):
    """Tried to create a vault where one already exists."""


def _atomic_write(path: Path, data: bytes) -> None:
    """Write ``data`` so that ``path`` always holds either the old or the new file."""
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_BINARY", 0), 0o600)
    try:
        with os.fdopen(fd, "wb") as file:
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
        os.replace(tmp, path)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise
    if os.name == "posix":  # persist the rename itself
        dir_fd = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)


class Vault:
    """An unlocked vault."""

    def __init__(self, path: Path, key: bytes, params: KdfParams, database: Database) -> None:
        self._path = path
        self._key: bytes | None = key
        self._params = params
        self._db: Database | None = database
        self._save_lock = asyncio.Lock()

    # ----- opening --------------------------------------------------------- #
    @classmethod
    async def create(cls, path: Path, passphrase: str) -> Vault:
        params = KdfParams()
        key = await asyncio.to_thread(params.derive_key, passphrase)
        vault = cls(path, key, params, Database.create())
        await vault.save()
        return vault

    @classmethod
    async def open(cls, path: Path, passphrase: str) -> Vault:
        try:
            blob = await asyncio.to_thread(path.read_bytes)
            params = read_params(blob)
        except OSError as error:
            raise VaultCorruptedError(f"Could not read the vault file: {error.strerror}.") from error
        except CipherError as error:
            raise VaultCorruptedError(str(error)) from error

        key = await asyncio.to_thread(params.derive_key, passphrase)
        try:
            plaintext = await asyncio.to_thread(decrypt, blob, key)
        except DecryptionError:
            raise WrongPassphraseError("Incorrect passphrase.") from None

        try:
            database = Database.from_bytes(plaintext)
        except InvalidDatabaseError as error:
            raise VaultCorruptedError(str(error)) from error
        return cls(path, key, params, database)

    # ----- usage ----------------------------------------------------------- #
    @property
    def db(self) -> Database:
        if self._db is None:
            raise VaultError("The vault is locked.")
        return self._db

    @property
    def is_open(self) -> bool:
        return self._db is not None

    async def save(self) -> None:
        """Encrypt the current database and write it to disk."""
        async with self._save_lock:
            # Snapshot inside the lock so the newest state is always written last.
            snapshot = self.db.to_bytes()
            key, params = self._key, self._params
            assert key is not None
            await asyncio.to_thread(lambda: _atomic_write(self._path, encrypt(snapshot, key, params)))

    async def verify(self, passphrase: str) -> bool:
        """Check a passphrase against the open vault (constant-time comparison)."""
        if self._key is None:
            return False
        candidate = await asyncio.to_thread(self._params.derive_key, passphrase)
        return hmac.compare_digest(candidate, self._key)

    async def change_passphrase(self, current: str, new: str) -> None:
        """Re-key the vault with a new passphrase (and a new random salt)."""
        if not await self.verify(current):
            raise WrongPassphraseError("The current passphrase is incorrect.")
        params = KdfParams()
        key = await asyncio.to_thread(params.derive_key, new)
        old_key, old_params = self._key, self._params
        self._key, self._params = key, params
        try:
            await self.save()
        except BaseException:
            self._key, self._params = old_key, old_params
            raise

    def close(self) -> None:
        """Drop the decrypted database and the key from memory."""
        if self._db is not None:
            self._db.close()
        self._db = None
        self._key = None


@dataclass(frozen=True, slots=True)
class Session:
    """Callbacks through which the manager talks to one browser tab."""

    on_change: Callable[[], object]  # data was modified by another tab
    on_lock: Callable[[], object]  # the vault was locked


class VaultManager:
    """Owns the single unlocked vault shared by all authenticated sessions."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.name = path.stem
        self._vault: Vault | None = None
        self._sessions: dict[str, Session] = {}
        self._auth_lock = asyncio.Lock()
        self._failures = 0

    @property
    def exists(self) -> bool:
        return self.path.is_file()

    async def create(self, passphrase: str, session_id: str, session: Session) -> Vault:
        async with self._auth_lock:
            if self.exists:
                raise VaultExistsError("A vault already exists.")
            self._vault = await Vault.create(self.path, passphrase)
            self._sessions[session_id] = session
            return self._vault

    async def unlock(self, passphrase: str, session_id: str, session: Session) -> Vault:
        """Authenticate a session. Opens the vault if no other session has."""
        # The lock serialises attempts; together with the growing delay below it
        # makes online guessing through the UI pointless.
        async with self._auth_lock:
            try:
                if self._vault is None:
                    self._vault = await Vault.open(self.path, passphrase)
                elif not await self._vault.verify(passphrase):
                    raise WrongPassphraseError("Incorrect passphrase.")
            except WrongPassphraseError:
                self._failures += 1
                await asyncio.sleep(min(0.5 * 2 ** (self._failures - 1), 10.0))
                raise
            self._failures = 0
            self._sessions[session_id] = session
            return self._vault

    def release(self, session_id: str) -> None:
        """Forget a session; lock the vault when no session is left."""
        self._sessions.pop(session_id, None)
        if not self._sessions:
            self._close()

    def lock_all(self) -> None:
        """Lock the vault for every session."""
        sessions = list(self._sessions.values())
        self._sessions.clear()
        self._close()
        for session in sessions:
            session.on_lock()

    def notify_change(self, source_session_id: str) -> None:
        """Tell every other session that the data changed so it can refresh."""
        for session_id, session in list(self._sessions.items()):
            if session_id != source_session_id:
                session.on_change()

    def _close(self) -> None:
        if self._vault is not None:
            self._vault.close()
            self._vault = None


class InvalidVaultNameError(VaultError, ValueError):
    """The vault name cannot be used."""


MAX_VAULT_NAME_LENGTH = 40
VAULT_SUFFIX = ".cpv"
_NAME_PATTERN = re.compile(r"^[\w][\w .'()-]*$")
# Names Windows refuses as file names.
_RESERVED_NAMES = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}


def validate_vault_name(name: str) -> str:
    """Return the cleaned name, or raise :class:`InvalidVaultNameError`.

    The name becomes the file name, so path separators and other special
    characters are rejected.
    """
    name = " ".join((name or "").split())
    if not name:
        raise InvalidVaultNameError("Please enter a vault name.")
    if len(name) > MAX_VAULT_NAME_LENGTH:
        raise InvalidVaultNameError(f"The vault name must be at most {MAX_VAULT_NAME_LENGTH} characters.")
    if not _NAME_PATTERN.match(name):
        raise InvalidVaultNameError(
            "Use letters, numbers, spaces and - _ . ' ( ) only, starting with a letter or number."
        )
    if name.endswith(".") or name.split(".")[0].upper() in _RESERVED_NAMES:
        raise InvalidVaultNameError("This name cannot be used for a vault. Please choose another one.")
    return name


class VaultRegistry:
    """All vaults in a directory; one :class:`VaultManager` per vault file."""

    def __init__(self, directory: Path) -> None:
        self.directory = directory
        self._managers: dict[str, VaultManager] = {}

    def migrate_legacy(self, legacy_path: Path | None, name: str) -> None:
        """Move a single vault from an older version into the vault directory."""
        if legacy_path is None or not legacy_path.is_file() or self.names():
            return
        self.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        os.replace(legacy_path, self._path(validate_vault_name(name)))

    def names(self) -> list[str]:
        """Existing vaults, alphabetically."""
        if not self.directory.is_dir():
            return []
        files = (p for p in self.directory.iterdir() if p.suffix == VAULT_SUFFIX and p.is_file())
        return sorted((p.stem for p in files), key=str.casefold)

    def most_recent(self) -> str | None:
        """The vault that was modified last (a sensible default selection)."""
        names = self.names()
        if not names:
            return None
        return max(names, key=lambda n: self._path(n).stat().st_mtime)

    def find(self, name: str | None) -> str | None:
        """Exact stored name of an existing vault, matched case-insensitively."""
        if not name:
            return None
        wanted = name.casefold()
        return next((n for n in self.names() if n.casefold() == wanted), None)

    def manager(self, name: str) -> VaultManager:
        """Manager for an existing vault."""
        stored = self.find(name)
        if stored is None:
            raise VaultError(f"The vault “{name}” does not exist.")
        return self._manager(stored)

    def new_manager(self, name: str) -> VaultManager:
        """Manager for a vault that does not exist yet (call ``create`` on it)."""
        name = validate_vault_name(name)
        if self.find(name) is not None:
            raise VaultExistsError(f"A vault named “{name}” already exists.")
        return self._manager(name)

    def _manager(self, name: str) -> VaultManager:
        key = name.casefold()
        if key not in self._managers:
            self._managers[key] = VaultManager(self._path(name))
        return self._managers[key]

    def _path(self, name: str) -> Path:
        return self.directory / f"{name}{VAULT_SUFFIX}"
