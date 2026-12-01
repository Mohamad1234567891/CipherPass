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

Authenticated encryption for the CipherPass vault file.

The passphrase is stretched into a 256-bit key with Argon2id (memory-hard, so
brute-forcing passphrases on GPUs or ASICs is very expensive). The vault is then
encrypted with AES-256-GCM, which provides both confidentiality and integrity:
any modified byte makes decryption fail.

Vault file layout (integers are big-endian):

    offset  size  field
    0       5     magic             b"CPASS"
    5       1     format version    1
    6       4     Argon2id memory   KiB
    10      4     Argon2id passes
    14      4     Argon2id lanes
    18      16    salt              random, per passphrase
    34      12    nonce             random, per write
    46      n+16  ciphertext + GCM tag

The whole header is passed to AES-GCM as associated data, so tampering with the
KDF parameters, salt or nonce is detected as well.
"""

from __future__ import annotations

import secrets
import struct
import unicodedata
from dataclasses import dataclass, field

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.argon2 import Argon2id

MAGIC = b"CPASS"
FORMAT_VERSION = 1
KEY_SIZE = 32
SALT_SIZE = 16
NONCE_SIZE = 12

# Defaults: 256 MiB of memory and 4 passes (~0.25-1 s on typical hardware).
DEFAULT_MEMORY_KIB = 256 * 1024
DEFAULT_ITERATIONS = 4
DEFAULT_LANES = 4

# Bounds accepted when reading a file, so a crafted header cannot make the
# application allocate absurd amounts of memory or spin forever.
_MEMORY_RANGE = (19 * 1024, 4 * 1024 * 1024)
_ITERATIONS_RANGE = (1, 64)
_LANES_RANGE = (1, 64)

_HEADER = struct.Struct(f">{len(MAGIC)}sBIII{SALT_SIZE}s{NONCE_SIZE}s")
HEADER_SIZE = _HEADER.size


class CipherError(Exception):
    """Base class for encryption errors."""


class InvalidVaultFormat(CipherError):
    """The data is not a CipherPass vault (or uses an unsupported version)."""


class DecryptionError(CipherError):
    """Wrong passphrase, or the vault file has been modified/corrupted."""


@dataclass(frozen=True, slots=True)
class KdfParams:
    """Argon2id parameters stored (unencrypted) in the vault header."""

    salt: bytes = field(default_factory=lambda: secrets.token_bytes(SALT_SIZE))
    memory_kib: int = DEFAULT_MEMORY_KIB
    iterations: int = DEFAULT_ITERATIONS
    lanes: int = DEFAULT_LANES

    def derive_key(self, passphrase: str) -> bytes:
        """Stretch ``passphrase`` into a 256-bit key. CPU/memory heavy by design."""
        # NFC normalisation: the same passphrase typed on different systems
        # (composed vs. decomposed accents) must produce the same key.
        secret = unicodedata.normalize("NFC", passphrase).encode("utf-8")
        kdf = Argon2id(
            salt=self.salt,
            length=KEY_SIZE,
            iterations=self.iterations,
            lanes=self.lanes,
            memory_cost=self.memory_kib,
        )
        return kdf.derive(secret)


def read_params(blob: bytes) -> KdfParams:
    """Parse and validate the KDF parameters from a vault file header."""
    if len(blob) < HEADER_SIZE + 16:
        raise InvalidVaultFormat("File is too small to be a CipherPass vault.")

    magic, version, memory, iterations, lanes, salt, _nonce = _HEADER.unpack_from(blob)
    if magic != MAGIC:
        raise InvalidVaultFormat("File is not a CipherPass vault.")
    if version != FORMAT_VERSION:
        raise InvalidVaultFormat(f"Unsupported vault format version {version}.")
    if not (
        _MEMORY_RANGE[0] <= memory <= _MEMORY_RANGE[1]
        and _ITERATIONS_RANGE[0] <= iterations <= _ITERATIONS_RANGE[1]
        and _LANES_RANGE[0] <= lanes <= _LANES_RANGE[1]
    ):
        raise InvalidVaultFormat("Vault header contains invalid key-derivation parameters.")

    return KdfParams(salt=salt, memory_kib=memory, iterations=iterations, lanes=lanes)


def encrypt(plaintext: bytes, key: bytes, params: KdfParams) -> bytes:
    """Encrypt ``plaintext`` into a complete vault file (header + ciphertext)."""
    nonce = secrets.token_bytes(NONCE_SIZE)
    header = _HEADER.pack(
        MAGIC, FORMAT_VERSION, params.memory_kib, params.iterations, params.lanes, params.salt, nonce
    )
    return header + AESGCM(key).encrypt(nonce, plaintext, header)


def decrypt(blob: bytes, key: bytes) -> bytes:
    """Decrypt a vault file. Raises :class:`DecryptionError` on any failure."""
    read_params(blob)  # validates the header
    header = blob[:HEADER_SIZE]
    nonce = header[-NONCE_SIZE:]
    try:
        return AESGCM(key).decrypt(nonce, blob[HEADER_SIZE:], header)
    except InvalidTag:
        raise DecryptionError("Incorrect passphrase or damaged vault file.") from None
