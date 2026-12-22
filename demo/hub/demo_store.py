# SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
# SPDX-License-Identifier: GPL-3.0-or-later
"""The demo's invitations, accounts and authorised browsers: one SQLite file.

The hub (demo_auth.py), the session page (session.py) and the administrator's command
(demo_admin.py) open the same file, in the hub's state folder. Pure Python, without the
hub: the tests (test_demo_store.py) run it anywhere with `python3 -m unittest`.

Objects and states (the design « Démo privée : accès sur invitation »):
- invitation: once (one use) or link (counted uses); active until its end, its last use
  or a revocation; it never becomes active again;
- account: one person, the identity given by a sign-in provider (provider + sub);
- browser: an authorised browser of an account; authorised until DEMO_BROWSER_IDLE_DAYS
  without use, DEMO_BROWSER_MAX_DAYS after its authorisation, or a revocation.

A code or a browser identifier is 128 random bits. Only its SHA-256 digest is kept.
"""
import contextlib
import dataclasses
import hashlib
import secrets
import sqlite3
import time

DAY = 86400.0

SCHEMA = """
CREATE TABLE IF NOT EXISTS invitation (
    n INTEGER PRIMARY KEY,
    digest TEXT NOT NULL UNIQUE,
    kind TEXT NOT NULL,
    comment TEXT NOT NULL,
    created REAL NOT NULL,
    expires REAL NOT NULL,
    max_uses INTEGER NOT NULL,
    uses INTEGER NOT NULL DEFAULT 0,
    revoked REAL
);
CREATE TABLE IF NOT EXISTS account (
    n INTEGER PRIMARY KEY,
    provider TEXT NOT NULL,
    sub TEXT NOT NULL,
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    created REAL NOT NULL,
    invitation INTEGER,
    UNIQUE (provider, sub)
);
CREATE TABLE IF NOT EXISTS browser (
    n INTEGER PRIMARY KEY,
    digest TEXT NOT NULL UNIQUE,
    account INTEGER NOT NULL,
    invitation INTEGER,
    created REAL NOT NULL,
    last_used REAL NOT NULL,
    ended REAL
);
CREATE TABLE IF NOT EXISTS visit (
    account INTEGER PRIMARY KEY,
    requested REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS action (
    n INTEGER PRIMARY KEY,
    kind TEXT NOT NULL,
    username TEXT NOT NULL,
    created REAL NOT NULL
);
"""

# Results of a sign-in (table R of the design).
OK = "ok"
REFUSED_MAIL = "mail"  # R1: the provider gives no validated address
REFUSED_INVITATION = "invitation"  # R2 (and R6 in the strict variant of D4)
REFUSED_BROWSERS = "browsers"  # R7


def digest(code):
    return hashlib.sha256(code.encode("utf-8")).hexdigest()


def new_code():
    """128 random bits, for a link or a cookie."""
    return secrets.token_urlsafe(16)


def username(account_n):
    """The hub's name of an account: a number, never the person's name."""
    return f"a{account_n}"


def account_number(name):
    if not (name.startswith("a") and name[1:].isdigit()):
        return None
    return int(name[1:])


@dataclasses.dataclass
class Limits:
    """The limits of demo.env, each with its ceiling (the design, « Limites chiffrées »)."""

    invite_days: float = 7
    link_days: float = 30
    link_uses: int = 10
    browser_idle_days: float = 90
    browser_max_days: float = 365
    browsers_per_account: int = 5
    # D4: a known account in a new browser is accepted by the sign-in alone.
    new_browser_needs_invitation: bool = False

    CEILINGS = {"invite_days": 30, "link_days": 365, "link_uses": 100, "browser_idle_days": 365}

    def check(self):
        for name, ceiling in self.CEILINGS.items():
            value = getattr(self, name)
            if not 0 < value <= ceiling:
                raise ValueError(f"{name} = {value}: between 0 and {ceiling}")
        if self.browsers_per_account < 1:
            raise ValueError("browsers_per_account: 1 at least")
        if self.browser_max_days < self.browser_idle_days:
            raise ValueError("browser_max_days is shorter than browser_idle_days")
        return self


@dataclasses.dataclass
class SignIn:
    """What a sign-in provider gives back."""

    provider: str
    sub: str
    name: str
    email: str
    email_verified: bool


@dataclasses.dataclass
class Result:
    outcome: str
    account: int = None
    browser_code: str = None  # a new authorised browser: its identifier, for the cookie
    used_invitation: bool = False


class Store:
    def __init__(self, path, limits=None, clock=time.time):
        self.path = path
        self.limits = (limits or Limits()).check()
        self.clock = clock
        db = sqlite3.connect(self.path, timeout=10)
        try:
            db.executescript(SCHEMA)
        finally:
            db.close()

    @contextlib.contextmanager
    def _db(self):
        """One connection per operation, in one transaction (BEGIN IMMEDIATE: the writes
        of the hub, the session page and the command never interleave)."""
        db = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        db.row_factory = sqlite3.Row
        try:
            db.execute("BEGIN IMMEDIATE")
            yield db
            db.execute("COMMIT")
        except BaseException:
            if db.in_transaction:
                db.execute("ROLLBACK")
            raise
        finally:
            db.close()

    # --- invitations

    def invite(self, comment, days=None, uses=None, kind="once"):
        """A new invitation (once) or link (counted uses). Returns (number, code)."""
        lim = self.limits
        if kind == "once":
            days = lim.invite_days if days is None else days
            ceiling, uses = Limits.CEILINGS["invite_days"], 1
        else:
            days = lim.link_days if days is None else days
            uses = lim.link_uses if uses is None else uses
            ceiling = Limits.CEILINGS["link_days"]
            if not 0 < uses <= Limits.CEILINGS["link_uses"]:
                raise ValueError(f"uses: between 1 and {Limits.CEILINGS['link_uses']}")
        if not 0 < days <= ceiling:
            raise ValueError(f"days: between 0 and {ceiling}")
        code, now = new_code(), self.clock()
        with self._db() as db:
            cur = db.execute(
                "INSERT INTO invitation (digest, kind, comment, created, expires, max_uses)"
                " VALUES (?, ?, ?, ?, ?, ?)",
                (digest(code), kind, comment, now, now + days * DAY, uses),
            )
            return cur.lastrowid, code

    @staticmethod
    def _invitation_active(row, now):
        return (
            row is not None
            and row["revoked"] is None
            and row["expires"] > now
            and row["uses"] < row["max_uses"]
        )

    def invitation_for_code(self, code):
        """The number of an active invitation, or None (unknown, ended, used, revoked)."""
        with self._db() as db:
            row = db.execute("SELECT * FROM invitation WHERE digest = ?", (digest(code),)).fetchone()
            return row["n"] if self._invitation_active(row, self.clock()) else None

    def revoke_invitation(self, n):
        with self._db() as db:
            return db.execute(
                "UPDATE invitation SET revoked = ? WHERE n = ? AND revoked IS NULL",
                (self.clock(), n),
            ).rowcount == 1

    def invitations(self, limit=50):
        now = self.clock()
        with self._db() as db:
            rows = db.execute(
                "SELECT * FROM invitation ORDER BY n DESC LIMIT ?", (limit,)
            ).fetchall()
            out = []
            for r in rows:
                accounts = [
                    username(a["n"])
                    for a in db.execute("SELECT n FROM account WHERE invitation = ?", (r["n"],))
                ]
                if r["revoked"] is not None:
                    state = "revoked"
                elif r["uses"] >= r["max_uses"]:
                    state = "used" if r["kind"] == "once" else "exhausted"
                elif r["expires"] <= now:
                    state = "expired"
                else:
                    state = "active"
                out.append(dict(r) | {"state": state, "accounts": accounts})
            return out

    # --- browsers

    def _browser_authorised(self, row, now):
        lim = self.limits
        return (
            row is not None
            and row["ended"] is None
            and row["last_used"] > now - lim.browser_idle_days * DAY
            and row["created"] > now - lim.browser_max_days * DAY
        )

    def browser_account(self, code, touch=True):
        """The account of an authorised browser, or None. A use moves its last use."""
        if not code:
            return None
        now = self.clock()
        with self._db() as db:
            row = db.execute("SELECT * FROM browser WHERE digest = ?", (digest(code),)).fetchone()
            if not self._browser_authorised(row, now):
                return None
            if db.execute("SELECT 1 FROM account WHERE n = ?", (row["account"],)).fetchone() is None:
                return None
            if touch and row["last_used"] < now - 60:
                db.execute("UPDATE browser SET last_used = ? WHERE n = ?", (now, row["n"]))
            return row["account"]

    def revoke_browser(self, n):
        """Ends a browser's authorisation. Returns the hub's name of its account, or None."""
        with self._db() as db:
            row = db.execute("SELECT account FROM browser WHERE n = ? AND ended IS NULL", (n,)).fetchone()
            if row is None:
                return None
            db.execute("UPDATE browser SET ended = ? WHERE n = ?", (self.clock(), n))
            name = username(row["account"])
            self._queue(db, "stop", name)
            return name

    def purge(self):
        """Removes the data of browsers ended or out of date for 30 days."""
        now, lim = self.clock(), self.limits
        with self._db() as db:
            for row in db.execute("SELECT * FROM browser").fetchall():
                end = row["ended"]
                if end is None:
                    end = min(
                        row["last_used"] + lim.browser_idle_days * DAY,
                        row["created"] + lim.browser_max_days * DAY,
                    )
                if end < now - 30 * DAY:
                    db.execute("DELETE FROM browser WHERE n = ?", (row["n"],))

    # --- sign-in (table R)

    def sign_in(self, who, invitation_n=None, browser_code=None):
        """Applies table R in one transaction: the invitation is checked and used in it.

        who: a SignIn. invitation_n: the invitation of the demo-invitation cookie, if any.
        browser_code: the browser's demo-browser cookie, if any."""
        if not who.email_verified or not who.email:
            return Result(REFUSED_MAIL)  # R1
        now, lim = self.clock(), self.limits
        with self._db() as db:
            inv = None
            if invitation_n is not None:
                inv = db.execute("SELECT * FROM invitation WHERE n = ?", (invitation_n,)).fetchone()
            inv_valid = self._invitation_active(inv, now)
            acc = db.execute(
                "SELECT * FROM account WHERE provider = ? AND sub = ?", (who.provider, who.sub)
            ).fetchone()
            if acc is None:
                if not inv_valid:
                    return Result(REFUSED_INVITATION)  # R2
                cur = db.execute(
                    "INSERT INTO account (provider, sub, name, email, created, invitation)"
                    " VALUES (?, ?, ?, ?, ?, ?)",
                    (who.provider, who.sub, who.name or who.email, who.email, now, inv["n"]),
                )
                account = cur.lastrowid
                self._use(db, inv["n"])
                return Result(OK, account, self._new_browser(db, account, inv["n"], now), True)  # R3
            account = acc["n"]
            # The provider's address may change; the account follows its sub (P12).
            db.execute("UPDATE account SET email = ? WHERE n = ?", (who.email, account))
            if browser_code:
                row = db.execute(
                    "SELECT * FROM browser WHERE digest = ?", (digest(browser_code),)
                ).fetchone()
                if self._browser_authorised(row, now) and row["account"] == account:
                    db.execute("UPDATE browser SET last_used = ? WHERE n = ?", (now, row["n"]))
                    return Result(OK, account)  # R4
            count = sum(
                1
                for row in db.execute("SELECT * FROM browser WHERE account = ?", (account,))
                if self._browser_authorised(row, now)
            )
            if count >= lim.browsers_per_account:
                return Result(REFUSED_BROWSERS, account)  # R7
            if inv_valid:
                self._use(db, inv["n"])
                return Result(OK, account, self._new_browser(db, account, inv["n"], now), True)  # R5
            if lim.new_browser_needs_invitation:
                return Result(REFUSED_INVITATION, account)  # R6, strict variant of D4
            return Result(OK, account, self._new_browser(db, account, None, now))  # R6

    @staticmethod
    def _use(db, n):
        db.execute("UPDATE invitation SET uses = uses + 1 WHERE n = ?", (n,))

    @staticmethod
    def _new_browser(db, account, invitation, now):
        code = new_code()
        db.execute(
            "INSERT INTO browser (digest, account, invitation, created, last_used)"
            " VALUES (?, ?, ?, ?, ?)",
            (digest(code), account, invitation, now, now),
        )
        return code

    # --- accounts

    def accounts(self):
        now = self.clock()
        with self._db() as db:
            out = []
            for a in db.execute("SELECT * FROM account ORDER BY n").fetchall():
                browsers = [
                    dict(b) | {"authorised": self._browser_authorised(b, now)}
                    for b in db.execute("SELECT * FROM browser WHERE account = ? ORDER BY n", (a["n"],))
                ]
                out.append(dict(a) | {"username": username(a["n"]), "browsers": browsers})
            return out

    def set_name(self, name, display):
        n = account_number(name)
        with self._db() as db:
            return db.execute("UPDATE account SET name = ? WHERE n = ?", (display, n)).rowcount == 1

    def remove_account(self, name):
        """Removes an account, its browsers and its visit; the hub stops and removes it."""
        n = account_number(name)
        with self._db() as db:
            if db.execute("DELETE FROM account WHERE n = ?", (n,)).rowcount != 1:
                return False
            db.execute("DELETE FROM browser WHERE account = ?", (n,))
            db.execute("DELETE FROM visit WHERE account = ?", (n,))
            self._queue(db, "remove", name)
            return True

    def accounts_of_invitation(self, n):
        with self._db() as db:
            return [username(r["n"]) for r in db.execute("SELECT n FROM account WHERE invitation = ?", (n,))]

    def account_exists(self, name):
        n = account_number(name)
        with self._db() as db:
            return n is not None and db.execute("SELECT 1 FROM account WHERE n = ?", (n,)).fetchone() is not None

    # --- actions for the hub (stop an instance, remove a user)

    def _queue(self, db, kind, name):
        db.execute(
            "INSERT INTO action (kind, username, created) VALUES (?, ?, ?)", (kind, name, self.clock())
        )

    def take_actions(self):
        with self._db() as db:
            rows = db.execute("SELECT * FROM action ORDER BY n").fetchall()
            db.execute("DELETE FROM action")
            return [(r["kind"], r["username"]) for r in rows]

    # --- visits: a new visit starts only from « Enter » on the entrance page

    def request_visit(self, name):
        with self._db() as db:
            db.execute(
                "INSERT OR REPLACE INTO visit (account, requested) VALUES (?, ?)",
                (account_number(name), self.clock()),
            )

    def visit_requested(self, name, take=False, within=600):
        """A visit asked for in the last `within` seconds; `take` uses it (at the start)."""
        n = account_number(name)
        with self._db() as db:
            row = db.execute("SELECT requested FROM visit WHERE account = ?", (n,)).fetchone()
            fresh = row is not None and row["requested"] > self.clock() - within
            if fresh and take:
                db.execute("DELETE FROM visit WHERE account = ?", (n,))
            return fresh
