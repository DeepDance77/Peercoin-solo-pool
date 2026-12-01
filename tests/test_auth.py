import os
import stat
import tempfile
import unittest

from app.auth import (LOCKOUT, MAX_FAILURES, MIN_PASSWORD_LENGTH, SESSION_SECONDS, AuthError, AuthStore,
                      check_password_policy)
from app.db import Database

PW = "correct horse battery"


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Database(os.path.join(self.tmp.name, "pool.db")).open()
        self.code_path = os.path.join(self.tmp.name, "secrets", "setup-code")
        self.t = [1_000_000.0]
        self.auth = AuthStore(self.db, setup_code_path=self.code_path, clock=lambda: self.t[0])

    def tearDown(self):
        self.db.close()
        self.tmp.cleanup()

    def setup_admin(self):
        code = self.auth.ensure_setup_code()
        self.auth.setup(PW, code)

    def code_of(self, fn):
        with self.assertRaises(AuthError) as ctx:
            fn()
        return ctx.exception.code


class SetupTest(Base):
    def test_setup_code_is_created_private_and_stable(self):
        code = self.auth.ensure_setup_code()
        self.assertEqual(len(code), 16)
        mode = stat.S_IMODE(os.stat(self.code_path).st_mode)
        self.assertEqual(mode, 0o600)
        self.assertEqual(self.auth.ensure_setup_code(), code)                      # bleibt gleich bis zur Einrichtung

    def test_setup_requires_the_code(self):
        self.auth.ensure_setup_code()
        self.assertEqual(self.code_of(lambda: self.auth.setup(PW, "wrong-code")), "bad_setup_code")
        self.assertEqual(self.code_of(lambda: self.auth.setup(PW, None)), "bad_setup_code")
        self.assertFalse(self.auth.has_admin())

    def test_setup_succeeds_consumes_code_and_works_only_once(self):
        code = self.auth.ensure_setup_code()
        self.auth.setup(PW, code)
        self.assertTrue(self.auth.has_admin())
        self.assertFalse(os.path.exists(self.code_path))
        self.assertIsNone(self.auth.ensure_setup_code())
        self.assertEqual(self.code_of(lambda: self.auth.setup("another password 1", code)), "already_setup")

    def test_password_is_stored_as_salted_scrypt_hash_not_plain(self):
        self.setup_admin()
        row = self.db.query_one("SELECT * FROM admin")
        self.assertNotIn(PW.encode(), bytes(row["hash"]) + bytes(row["salt"]))
        self.assertEqual((len(row["salt"]), len(row["hash"]), row["n"], row["r"], row["p"]), (16, 32, 2 ** 14, 8, 1))
        with open(self.db.path, "rb") as fh:
            self.assertNotIn(PW.encode(), fh.read())

    def test_two_installations_get_different_hashes(self):
        self.setup_admin()
        first = bytes(self.db.query_one("SELECT hash FROM admin")["hash"])
        db2 = Database(os.path.join(self.tmp.name, "other.db")).open()
        a2 = AuthStore(db2, setup_code_path=os.path.join(self.tmp.name, "c2"))
        a2.setup(PW, a2.ensure_setup_code())
        self.assertNotEqual(first, bytes(db2.query_one("SELECT hash FROM admin")["hash"]))
        db2.close()

    def test_password_policy(self):
        for bad in ("short", "a" * 9, "aaaaaaaaaaaa", "x" * 300, None, 12345678901):
            with self.assertRaises(AuthError, msg=repr(bad)):
                check_password_policy(bad)
        check_password_policy("a" * MIN_PASSWORD_LENGTH + "bcd")

    def test_weak_password_does_not_consume_the_code(self):
        code = self.auth.ensure_setup_code()
        self.assertEqual(self.code_of(lambda: self.auth.setup("short", code)), "weak_password")
        self.assertTrue(os.path.exists(self.code_path))
        self.auth.setup(PW, code)


class LoginTest(Base):
    def test_login_verify_logout(self):
        self.setup_admin()
        token = self.auth.login(PW)
        self.assertTrue(self.auth.verify(token))
        self.assertGreaterEqual(len(token), 40)
        self.auth.logout(token)
        self.assertFalse(self.auth.verify(token))

    def test_token_is_not_stored_in_clear(self):
        self.setup_admin()
        token = self.auth.login(PW)
        self.assertEqual(self.db.query("SELECT token_hash FROM sessions")[0]["token_hash"] != token, True)
        with open(self.db.path, "rb") as fh:
            self.assertNotIn(token.encode(), fh.read())

    def test_wrong_password_and_no_admin(self):
        self.assertEqual(self.code_of(lambda: self.auth.login(PW)), "bad_password")      # noch kein Admin
        self.setup_admin()
        self.assertEqual(self.code_of(lambda: self.auth.login("wrong password!")), "bad_password")
        self.assertEqual(self.code_of(lambda: self.auth.login(None)), "bad_password")
        self.assertEqual(self.code_of(lambda: self.auth.login("x" * 5000)), "bad_password")

    def test_verify_rejects_garbage_tokens(self):
        self.setup_admin()
        for bad in (None, "", "x" * 500, 5, "not-a-token"):
            self.assertFalse(self.auth.verify(bad))

    def test_session_expires(self):
        self.setup_admin()
        token = self.auth.login(PW)
        self.t[0] += SESSION_SECONDS - 1
        self.assertTrue(self.auth.verify(token))
        self.t[0] += 2
        self.assertFalse(self.auth.verify(token))

    def test_old_sessions_are_cleaned_on_login(self):
        self.setup_admin()
        self.auth.login(PW)
        self.t[0] += SESSION_SECONDS + 10
        self.auth.login(PW)
        self.assertEqual(self.db.table_counts()["sessions"], 1)

    def test_lockout_after_repeated_failures_per_ip(self):
        self.setup_admin()
        for _ in range(MAX_FAILURES):
            self.code_of(lambda: self.auth.login("bad password 123", "1.2.3.4"))
        self.assertEqual(self.code_of(lambda: self.auth.login(PW, "1.2.3.4")), "locked")        # selbst mit richtigem Passwort
        self.assertTrue(self.auth.verify(self.auth.login(PW, "5.6.7.8")))                     # andere IP unberuehrt
        self.t[0] += LOCKOUT + 1
        self.assertTrue(self.auth.verify(self.auth.login(PW, "1.2.3.4")))

    def test_failures_outside_the_window_do_not_add_up(self):
        self.setup_admin()
        for _ in range(MAX_FAILURES - 1):
            self.code_of(lambda: self.auth.login("bad password 123", "9.9.9.9"))
            self.t[0] += 400
        self.code_of(lambda: self.auth.login("bad password 123", "9.9.9.9"))
        self.assertTrue(self.auth.verify(self.auth.login(PW, "9.9.9.9")))

    def test_successful_login_resets_failures(self):
        self.setup_admin()
        for _ in range(MAX_FAILURES - 1):
            self.code_of(lambda: self.auth.login("bad password 123", "3.3.3.3"))
        self.auth.login(PW, "3.3.3.3")
        for _ in range(MAX_FAILURES - 1):
            self.code_of(lambda: self.auth.login("bad password 123", "3.3.3.3"))
        self.auth.login(PW, "3.3.3.3")

    def test_setup_code_guessing_is_rate_limited_too(self):
        self.auth.ensure_setup_code()
        for _ in range(MAX_FAILURES):
            self.code_of(lambda: self.auth.setup(PW, "0000000000000000", "6.6.6.6"))
        self.assertEqual(self.code_of(lambda: self.auth.setup(PW, self.auth.ensure_setup_code(), "6.6.6.6")), "locked")

    def test_failure_memory_is_bounded(self):
        self.setup_admin()
        for i in range(1500):
            self.auth._record_failure(f"10.0.{i // 250}.{i % 250}")
        self.assertLessEqual(len(self.auth._failures), 1000)


class ChangePasswordTest(Base):
    def test_change_password_invalidates_all_sessions(self):
        self.setup_admin()
        t1, t2 = self.auth.login(PW), self.auth.login(PW)
        self.auth.change_password(PW, "a brand new passphrase")
        self.assertFalse(self.auth.verify(t1) or self.auth.verify(t2))
        self.assertEqual(self.code_of(lambda: self.auth.login(PW)), "bad_password")
        self.assertTrue(self.auth.verify(self.auth.login("a brand new passphrase")))

    def test_change_needs_old_password_and_policy(self):
        self.setup_admin()
        self.assertEqual(self.code_of(lambda: self.auth.change_password("nope nope nope", "a brand new passphrase")), "bad_password")
        self.assertEqual(self.code_of(lambda: self.auth.change_password(PW, "short")), "weak_password")
        self.assertTrue(self.auth.verify(self.auth.login(PW)))                                # altes Passwort gilt weiter


if __name__ == "__main__":
    unittest.main()
