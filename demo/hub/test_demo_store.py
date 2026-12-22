# SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of the private demo's store, table R and the administrator's command, without
the hub: python3 -m unittest test_demo_store (in demo/hub)."""
import os
import tempfile
import unittest

import demo_admin
import demo_store
from demo_store import DAY, SignIn


class Clock:
    def __init__(self):
        self.t = 1_800_000_000.0

    def __call__(self):
        return self.t


def who(sub="1", verified=True, provider="google", name="Ann", email="ann@example.org"):
    return SignIn(provider, sub, name, email, verified)


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.clock = Clock()
        self.store = self.make()

    def make(self, **limits):
        return demo_store.Store(
            os.path.join(self.dir.name, "auth.sqlite"), demo_store.Limits(**limits), self.clock
        )

    def tearDown(self):
        self.dir.cleanup()


class Invitations(Base):
    def test_once_is_used_once(self):
        n, code = self.store.invite("aunt")
        self.assertEqual(self.store.invitation_for_code(code), n)
        r = self.store.sign_in(who(), n)
        self.assertEqual(r.outcome, demo_store.OK)
        self.assertTrue(r.used_invitation)
        self.assertIsNone(self.store.invitation_for_code(code))
        # R2: a second person with the same invitation.
        self.assertEqual(self.store.sign_in(who("2"), n).outcome, demo_store.REFUSED_INVITATION)

    def test_link_counts_its_uses(self):
        n, code = self.store.invite("friends", kind="link", uses=2)
        self.assertEqual(self.store.sign_in(who("1"), n).outcome, demo_store.OK)
        self.assertEqual(self.store.sign_in(who("2"), n).outcome, demo_store.OK)
        # P16: the ceiling reached during the round trip.
        self.assertEqual(self.store.sign_in(who("3"), n).outcome, demo_store.REFUSED_INVITATION)
        self.assertEqual(self.store.invitations()[0]["state"], "exhausted")
        self.assertEqual(self.store.invitations()[0]["accounts"], ["a1", "a2"])

    def test_expired_and_revoked(self):
        n, code = self.store.invite("x", days=1)
        self.clock.t += 2 * DAY
        self.assertIsNone(self.store.invitation_for_code(code))
        self.assertEqual(self.store.sign_in(who(), n).outcome, demo_store.REFUSED_INVITATION)
        n2, code2 = self.store.invite("y")
        self.assertTrue(self.store.revoke_invitation(n2))
        self.assertIsNone(self.store.invitation_for_code(code2))
        self.assertEqual(self.store.sign_in(who(), n2).outcome, demo_store.REFUSED_INVITATION)
        self.assertFalse(self.store.revoke_invitation(n2))

    def test_limits(self):
        with self.assertRaises(ValueError):
            self.store.invite("x", days=31)
        with self.assertRaises(ValueError):
            self.store.invite("x", kind="link", uses=101)
        with self.assertRaises(ValueError):
            self.make(link_days=400)

    def test_only_digests_are_kept(self):
        _, code = self.store.invite("x")
        with open(self.store.path, "rb") as f:
            self.assertNotIn(code.encode(), f.read())


class TableR(Base):
    def test_r1_mail_not_validated(self):
        n, _ = self.store.invite("x")
        self.assertEqual(self.store.sign_in(who(verified=False), n).outcome, demo_store.REFUSED_MAIL)
        self.assertEqual(self.store.invitations()[0]["uses"], 0)

    def test_r2_no_invitation(self):
        self.assertEqual(self.store.sign_in(who()).outcome, demo_store.REFUSED_INVITATION)

    def test_r3_r4_r5_r6_r7(self):
        n, _ = self.store.invite("x")
        r3 = self.store.sign_in(who(), n)
        self.assertEqual((r3.outcome, r3.account), (demo_store.OK, 1))
        # R4: the same browser, no invitation used.
        n2, _ = self.store.invite("y")
        r4 = self.store.sign_in(who(), n2, r3.browser_code)
        self.assertEqual((r4.outcome, r4.browser_code, r4.used_invitation), (demo_store.OK, None, False))
        # R5: a new browser with an invitation.
        r5 = self.store.sign_in(who(), n2)
        self.assertTrue(r5.used_invitation and r5.browser_code)
        # R6: a new browser by the sign-in alone (D4).
        codes = [self.store.sign_in(who()).browser_code for _ in range(3)]
        self.assertTrue(all(codes))
        # R7: the sixth browser.
        self.assertEqual(self.store.sign_in(who()).outcome, demo_store.REFUSED_BROWSERS)

    def test_r6_strict_variant(self):
        store = self.make(new_browser_needs_invitation=True)
        n, _ = store.invite("x")
        store.sign_in(who(), n)
        self.assertEqual(store.sign_in(who()).outcome, demo_store.REFUSED_INVITATION)

    def test_browser_of_another_account_is_new(self):
        n, _ = self.store.invite("x", kind="link")
        a = self.store.sign_in(who("1"), n)
        b = self.store.sign_in(who("2"), n, a.browser_code)
        self.assertEqual(b.account, 2)
        self.assertTrue(b.browser_code)

    def test_mail_change_follows_sub(self):
        n, _ = self.store.invite("x")
        r = self.store.sign_in(who(), n)
        self.store.sign_in(who(email="new@example.org"), None, r.browser_code)
        self.assertEqual(self.store.accounts()[0]["email"], "new@example.org")

    def test_name_missing_gives_mail(self):
        n, _ = self.store.invite("x")
        self.store.sign_in(who(provider="apple", name=""), n)
        self.assertEqual(self.store.accounts()[0]["name"], "ann@example.org")


class Browsers(Base):
    def setUp(self):
        super().setUp()
        n, _ = self.store.invite("x")
        self.code = self.store.sign_in(who(), n).browser_code

    def test_authorised(self):
        self.assertEqual(self.store.browser_account(self.code), 1)
        self.assertIsNone(self.store.browser_account("unknown"))
        self.assertIsNone(self.store.browser_account(None))

    def test_idle_then_max(self):
        self.clock.t += 89 * DAY
        self.assertEqual(self.store.browser_account(self.code), 1)
        self.clock.t += 89 * DAY
        self.assertEqual(self.store.browser_account(self.code), 1)
        self.clock.t += 91 * DAY
        self.assertIsNone(self.store.browser_account(self.code))

    def test_max_days(self):
        for _ in range(5):
            self.clock.t += 80 * DAY
            self.store.browser_account(self.code)
        self.assertIsNone(self.store.browser_account(self.code))

    def test_revoke_queues_a_stop(self):
        self.assertEqual(self.store.revoke_browser(1), "a1")
        self.assertIsNone(self.store.browser_account(self.code))
        self.assertEqual(self.store.take_actions(), [("stop", "a1")])
        self.assertEqual(self.store.take_actions(), [])
        self.assertIsNone(self.store.revoke_browser(1))

    def test_remove_account(self):
        self.assertTrue(self.store.remove_account("a1"))
        self.assertIsNone(self.store.browser_account(self.code))
        self.assertEqual(self.store.take_actions(), [("remove", "a1")])
        self.assertEqual(self.store.accounts(), [])
        self.assertFalse(self.store.remove_account("a1"))

    def test_purge_after_30_days(self):
        self.store.revoke_browser(1)
        self.clock.t += 29 * DAY
        self.store.purge()
        self.assertEqual(len(self.store.accounts()[0]["browsers"]), 1)
        self.clock.t += 2 * DAY
        self.store.purge()
        self.assertEqual(self.store.accounts()[0]["browsers"], [])


class VisitsAndPending(Base):
    def test_visit_used_once(self):
        self.assertFalse(self.store.visit_requested("a1"))
        self.store.request_visit("a1")
        self.assertTrue(self.store.visit_requested("a1"))
        self.assertTrue(self.store.visit_requested("a1", take=True))
        self.assertFalse(self.store.visit_requested("a1"))

    def test_visit_out_of_date(self):
        self.store.request_visit("a1")
        self.clock.t += 601
        self.assertFalse(self.store.visit_requested("a1", take=True))


class Admin(Base):
    def run_admin(self, *args):
        lines = []
        code = demo_admin.main(args, self.store, lines.append, {"DEMO_HOST": "demo.example.org"})
        return code, "\n".join(lines)

    def test_invite_and_list(self):
        code, out = self.run_admin("invite", "aunt")
        self.assertEqual(code, 0)
        self.assertIn("https://demo.example.org/hub/invite/", out)
        link = out.rsplit("/", 1)[1]
        code, out = self.run_admin("invitations")
        self.assertIn("aunt", out)
        self.assertIn("active", out)
        self.assertNotIn(link, out)

    def test_link_revoke_remove(self):
        self.run_admin("link", "friends", "10", "3")
        self.store.sign_in(who("1"), 1)
        self.store.sign_in(who("2"), 1)
        self.assertEqual(self.run_admin("revoke", "invitation", "1")[0], 0)
        code, out = self.run_admin("remove", "--invitation", "1")
        self.assertIn("a1 a2", out)
        self.assertEqual(self.store.accounts(), [])

    def test_accounts_name_and_browser(self):
        self.run_admin("invite", "x")
        self.store.sign_in(who(provider="apple", name=""), 1)
        self.assertEqual(self.run_admin("accounts", "--name", "a1", "Ann")[0], 0)
        code, out = self.run_admin("accounts")
        self.assertIn("Ann", out)
        self.assertIn("browser 1\tauthorised", out)
        self.assertEqual(self.run_admin("revoke", "browser", "1")[0], 0)
        self.assertEqual(self.run_admin("revoke", "browser", "1")[0], 1)

    def test_errors(self):
        self.assertEqual(self.run_admin("invite", "x", "40")[0], 1)
        self.assertEqual(self.run_admin()[0], 2)
        self.assertEqual(self.run_admin("remove", "a9")[0], 1)


if __name__ == "__main__":
    unittest.main()
