"""Tests for the CipherPass core (encryption, database, vault).

Run from the project root:
    .venv/bin/python -m unittest discover -s tests -v
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from Core.DataBase import (  # noqa: E402
    Database,
    DuplicateCategoryError,
    NotFoundError,
    ValidationError,
)
from Core.Encryption import (  # noqa: E402
    DecryptionError,
    InvalidVaultFormat,
    KdfParams,
    decrypt,
    encrypt,
    read_params,
)
from Core.passwords import estimate_strength, generate_password  # noqa: E402
from Core.vault import (  # noqa: E402
    InvalidVaultNameError,
    Session,
    Vault,
    VaultExistsError,
    VaultManager,
    VaultRegistry,
    WrongPassphraseError,
    validate_vault_name,
)  # noqa: E402

# Cheap KDF parameters keep the test suite fast; production defaults are much higher.
FAST = dict(memory_kib=19 * 1024, iterations=1, lanes=1)


class CipherTests(unittest.TestCase):
    def setUp(self) -> None:
        self.params = KdfParams(**FAST)
        self.key = self.params.derive_key("correct horse battery staple")

    def test_round_trip(self) -> None:
        blob = encrypt(b"secret data", self.key, self.params)
        self.assertNotIn(b"secret data", blob)
        self.assertEqual(decrypt(blob, self.key), b"secret data")

    def test_fresh_nonce_every_time(self) -> None:
        self.assertNotEqual(encrypt(b"x", self.key, self.params), encrypt(b"x", self.key, self.params))

    def test_wrong_key_fails(self) -> None:
        blob = encrypt(b"secret", self.key, self.params)
        with self.assertRaises(DecryptionError):
            decrypt(blob, self.params.derive_key("wrong passphrase"))

    def test_tampering_detected_everywhere(self) -> None:
        blob = encrypt(b"secret data", self.key, self.params)
        for index in (6, 20, 40, len(blob) - 1):  # KDF params, salt, nonce, tag
            tampered = bytearray(blob)
            tampered[index] ^= 0x01
            with self.subTest(index=index), self.assertRaises((DecryptionError, InvalidVaultFormat)):
                decrypt(bytes(tampered), self.key)

    def test_header_round_trip_and_validation(self) -> None:
        blob = encrypt(b"x", self.key, self.params)
        self.assertEqual(read_params(blob), self.params)
        with self.assertRaises(InvalidVaultFormat):
            read_params(b"NOTAVAULT" + blob[9:])

    def test_unicode_normalisation(self) -> None:
        composed, decomposed = "café passphrase", "café passphrase"
        self.assertEqual(self.params.derive_key(composed), self.params.derive_key(decomposed))


class DatabaseTests(unittest.TestCase):
    def setUp(self) -> None:
        self.db = Database.create()
        self.bank = self.db.add_category("Banking")
        self.work = self.db.add_category("Work")

    def tearDown(self) -> None:
        self.db.close()

    def test_categories_and_counts(self) -> None:
        self.db.add_password(self.bank, "Bank", "alice", "pw")
        cats = {c.name: c.password_count for c in self.db.list_categories()}
        self.assertEqual(cats, {"Banking": 1, "Work": 0})

    def test_duplicate_category_is_case_insensitive(self) -> None:
        with self.assertRaises(DuplicateCategoryError):
            self.db.add_category("  banking ")

    def test_validation(self) -> None:
        with self.assertRaises(ValidationError):
            self.db.add_category("   ")
        with self.assertRaises(ValidationError):
            self.db.add_password(self.bank, "", "user", "pw")
        with self.assertRaises(ValidationError):
            self.db.add_password(self.bank, "t" * 101, "user", "pw")

    def test_password_crud(self) -> None:
        pid = self.db.add_password(self.bank, " My Bank ", "alice", " spaced pw ")
        entry = self.db.get_password(pid)
        self.assertEqual((entry.title, entry.password), ("My Bank", " spaced pw "))

        self.db.update_password(pid, self.work, "Renamed", "bob", "new")
        entry = self.db.get_password(pid)
        self.assertEqual((entry.title, entry.username, entry.category_name), ("Renamed", "bob", "Work"))

        self.db.delete_password(pid)
        with self.assertRaises(NotFoundError):
            self.db.get_password(pid)

    def test_listing_per_category(self) -> None:
        self.db.add_password(self.bank, "b", "u", "p")
        self.db.add_password(self.bank, "A", "u", "p")
        self.db.add_password(self.work, "w", "u", "p")
        self.assertEqual([p.title for p in self.db.list_passwords(self.bank)], ["A", "b"])
        self.assertEqual(len(self.db.list_passwords()), 3)

    def test_search_titles_and_usernames_never_passwords(self) -> None:
        self.db.add_password(self.bank, "GitHub", "octo", "hunter2")
        self.db.add_password(self.work, "Mail", "github-bot", "x")
        self.db.add_password(self.work, "Other", "someone", "github")
        titles = [p.title for p in self.db.search_passwords("git")]
        self.assertEqual(titles, ["GitHub", "Mail"])  # prefix match first; password ignored
        self.assertEqual(self.db.search_passwords("hunter"), [])

    def test_search_wildcards_are_literal(self) -> None:
        self.db.add_password(self.bank, "100% safe", "u", "p")
        self.db.add_password(self.bank, "1000 safe", "u", "p")
        self.assertEqual([p.title for p in self.db.search_passwords("100%")], ["100% safe"])
        self.assertEqual(self.db.search_passwords("_"), [])

    def test_delete_category_cascades(self) -> None:
        self.db.add_password(self.bank, "Bank", "alice", "pw")
        self.db.delete_category(self.bank)
        self.assertEqual(self.db.count_passwords(), 0)

    def test_serialize_round_trip(self) -> None:
        self.db.add_password(self.bank, "Bank", "alice", "pw")
        copy = Database.from_bytes(self.db.to_bytes())
        self.assertEqual(copy.get_password(1).password, "pw")
        copy.close()


class VaultTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "vault.cpv"
        # Vaults created in tests use cheap KDF parameters.
        self._patch = patch("Core.vault.KdfParams", lambda: KdfParams(**FAST))
        self._patch.start()

    async def asyncTearDown(self) -> None:
        self._patch.stop()
        self.tmp.cleanup()

    async def test_create_save_reopen(self) -> None:
        vault = await Vault.create(self.path, "a long passphrase")
        cat = vault.db.add_category("Banking")
        vault.db.add_password(cat, "Bank", "alice", "s3cr3t-value")
        await vault.save()
        vault.close()

        raw = self.path.read_bytes()
        self.assertNotIn(b"s3cr3t-value", raw)
        self.assertNotIn(b"Banking", raw)
        if sys.platform != "win32":
            self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)

        reopened = await Vault.open(self.path, "a long passphrase")
        self.assertEqual(reopened.db.get_password(1).password, "s3cr3t-value")
        reopened.close()

    async def test_wrong_passphrase(self) -> None:
        (await Vault.create(self.path, "a long passphrase")).close()
        with self.assertRaises(WrongPassphraseError):
            await Vault.open(self.path, "not the passphrase")

    async def test_change_passphrase(self) -> None:
        vault = await Vault.create(self.path, "old passphrase!")
        with self.assertRaises(WrongPassphraseError):
            await vault.change_passphrase("wrong", "new passphrase!")
        await vault.change_passphrase("old passphrase!", "new passphrase!")
        vault.close()
        with self.assertRaises(WrongPassphraseError):
            await Vault.open(self.path, "old passphrase!")
        (await Vault.open(self.path, "new passphrase!")).close()

    async def test_manager_sessions(self) -> None:
        manager = VaultManager(self.path)
        events: list[str] = []

        def session(name: str) -> Session:
            return Session(on_change=lambda: events.append(f"{name}:change"),
                           on_lock=lambda: events.append(f"{name}:lock"))

        vault = await manager.create("a long passphrase", "tab1", session("tab1"))
        same = await manager.unlock("a long passphrase", "tab2", session("tab2"))
        self.assertIs(vault, same)

        with self.assertRaises(WrongPassphraseError):
            await manager.unlock("wrong", "tab3", session("tab3"))

        manager.notify_change("tab1")
        self.assertEqual(events, ["tab2:change"])

        manager.release("tab1")
        self.assertTrue(vault.is_open)
        manager.release("tab2")
        self.assertFalse(vault.is_open)

    async def test_lock_all(self) -> None:
        manager = VaultManager(self.path)
        locked: list[str] = []
        vault = await manager.create("a long passphrase", "tab1", Session(lambda: None, lambda: locked.append("tab1")))
        await manager.unlock("a long passphrase", "tab2", Session(lambda: None, lambda: locked.append("tab2")))
        manager.lock_all()
        self.assertEqual(sorted(locked), ["tab1", "tab2"])
        self.assertFalse(vault.is_open)


class RegistryTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name) / "vaults"
        self.registry = VaultRegistry(self.dir)
        self._patch = patch("Core.vault.KdfParams", lambda: KdfParams(**FAST))
        self._patch.start()

    async def asyncTearDown(self) -> None:
        self._patch.stop()
        self.tmp.cleanup()

    def test_name_validation(self) -> None:
        self.assertEqual(validate_vault_name("  Work   Stuff "), "Work Stuff")
        for bad in ("", "   ", "../evil", "a/b", "a\\b", ".hidden", "x" * 41, "CON", "name."):
            with self.subTest(bad=bad), self.assertRaises(InvalidVaultNameError):
                validate_vault_name(bad)

    async def test_multiple_vaults_are_independent(self) -> None:
        self.assertEqual(self.registry.names(), [])
        personal = await self.registry.new_manager("Personal").create("passphrase one", "t1", Session(print, print))
        work = await self.registry.new_manager("work").create("passphrase two", "t2", Session(print, print))
        personal.db.add_category("Home")
        await personal.save()
        self.assertEqual(self.registry.names(), ["Personal", "work"])
        self.assertEqual(work.db.list_categories(), [])

        with self.assertRaises(VaultExistsError):
            self.registry.new_manager("PERSONAL")
        self.assertIs(self.registry.manager("personal"), self.registry.manager("Personal"))
        with self.assertRaises(WrongPassphraseError):
            await self.registry.manager("work").unlock("passphrase one", "t3", Session(print, print))

    def test_legacy_migration(self) -> None:
        legacy = Path(self.tmp.name) / "vault.cpv"
        legacy.write_bytes(b"data")
        self.registry.migrate_legacy(legacy, "My Vault")
        self.assertFalse(legacy.exists())
        self.assertEqual(self.registry.names(), ["My Vault"])
        self.assertEqual(self.registry.most_recent(), "My Vault")


class PasswordToolTests(unittest.TestCase):
    def test_generator(self) -> None:
        pw = generate_password(24)
        self.assertEqual(len(pw), 24)
        self.assertTrue(any(c.isupper() for c in pw) and any(c.islower() for c in pw))
        self.assertTrue(any(c.isdigit() for c in pw))
        self.assertNotEqual(generate_password(), generate_password())

    def test_strength(self) -> None:
        self.assertEqual(estimate_strength("").score, 0)
        self.assertLess(estimate_strength("aaaaaaaaaaaa").score, 2)
        self.assertEqual(estimate_strength(generate_password(24)).score, 4)


if __name__ == "__main__":
    unittest.main()
