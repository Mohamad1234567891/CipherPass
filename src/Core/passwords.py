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

Password generation and strength estimation.
"""

from __future__ import annotations

import math
import secrets
import string
from dataclasses import dataclass

# Characters that are easy to confuse (l/1/I, O/0) are left out of generated passwords.
_LOWER = "abcdefghijkmnopqrstuvwxyz"
_UPPER = "ABCDEFGHJKLMNPQRSTUVWXYZ"
_DIGITS = "23456789"
_SYMBOLS = "!@#$%^&*()-_=+[]{};:,.?/"


def generate_password(length: int = 20) -> str:
    """Return a random password containing every character class.

    Uses the ``secrets`` module (cryptographically secure randomness).
    """
    if length < 8:
        raise ValueError("Generated passwords must be at least 8 characters long.")
    pools = (_LOWER, _UPPER, _DIGITS, _SYMBOLS)
    alphabet = "".join(pools)
    chars = [secrets.choice(pool) for pool in pools]
    chars += [secrets.choice(alphabet) for _ in range(length - len(chars))]
    secrets.SystemRandom().shuffle(chars)
    return "".join(chars)


@dataclass(frozen=True, slots=True)
class Strength:
    score: int  # 0 (very weak) .. 4 (very strong)
    label: str
    bits: float


_LABELS = ("Very weak", "Weak", "Fair", "Strong", "Very strong")


def estimate_strength(password: str) -> Strength:
    """Rough entropy-based strength estimate (character pool x length).

    Repeated characters are only counted once per occurrence of a new
    character, so ``aaaaaaaaaa`` is not mistaken for a strong password.
    """
    if not password:
        return Strength(0, _LABELS[0], 0.0)

    pool = 0
    if any(c in string.ascii_lowercase for c in password):
        pool += 26
    if any(c in string.ascii_uppercase for c in password):
        pool += 26
    if any(c in string.digits for c in password):
        pool += 10
    if any(c in string.punctuation or c == " " for c in password):
        pool += 33
    if any(ord(c) > 127 for c in password):
        pool += 100

    effective_length = min(len(password), len(set(password)) * 2)
    bits = effective_length * math.log2(max(pool, 2))

    if bits < 36:
        score = 0
    elif bits < 50:
        score = 1
    elif bits < 64:
        score = 2
    elif bits < 90:
        score = 3
    else:
        score = 4
    return Strength(score, _LABELS[score], bits)
