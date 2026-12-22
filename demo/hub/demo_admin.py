# SPDX-FileCopyrightText: 2026 William VITAL, FR (wvmscs)
# SPDX-License-Identifier: GPL-3.0-or-later
"""The administrator's command of the private demo, in the hub's container:

    docker compose exec hub demo-admin <command>

Commands:
    invite "comment" [days]           a one-use invitation; prints its link
    link "comment" [days] [uses]      a link with counted uses; prints it
    invitations                       the last invitations: state, uses, accounts made
    accounts                          the accounts and their browsers
    accounts --name <account> "name"  gives an account its displayed name
    revoke invitation <n>             the invitation or link cannot be used any more
    revoke browser <n>                ends a browser's authorisation; stops the instance
    remove <account>                  removes the account, its browsers, its instance
    remove --invitation <n>           removes every account made by that invitation

No list shows a code: the store keeps only its digest. The hub carries out a stop or a
removal within a few seconds.
"""
import datetime
import os
import sys

import demo_store


def store_from_env(env=os.environ):
    return demo_store.Store(
        env.get("DEMO_AUTH_DB", "/srv/jupyterhub/state/demo-auth.sqlite"), limits_from_env(env)
    )


def limits_from_env(env=os.environ):
    return demo_store.Limits(
        invite_days=float(env.get("DEMO_INVITE_DAYS", "7")),
        link_days=float(env.get("DEMO_LINK_DAYS", "30")),
        link_uses=int(env.get("DEMO_LINK_USES", "10")),
        browser_idle_days=float(env.get("DEMO_BROWSER_IDLE_DAYS", "90")),
        browser_max_days=float(env.get("DEMO_BROWSER_MAX_DAYS", "365")),
        browsers_per_account=int(env.get("DEMO_BROWSERS_PER_ACCOUNT", "5")),
        new_browser_needs_invitation=env.get("DEMO_NEW_BROWSER_NEEDS_INVITATION", "no") == "yes",
    )


def public_url(env=os.environ):
    return env.get("DEMO_PUBLIC_URL") or f"https://{env['DEMO_HOST']}"


def day(t):
    return datetime.datetime.fromtimestamp(t, datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC") if t else "-"


def main(argv, store=None, out=print, env=os.environ):
    store = store or store_from_env(env)
    args = list(argv)
    if not args:
        out(__doc__)
        return 2
    cmd = args.pop(0)
    try:
        if cmd in ("invite", "link") and args:
            comment = args[0]
            days = float(args[1]) if len(args) > 1 else None
            uses = int(args[2]) if cmd == "link" and len(args) > 2 else None
            n, code = store.invite(comment, days, uses, "once" if cmd == "invite" else "link")
            out(f"invitation {n}: {public_url(env).rstrip('/')}/hub/invite/{code}")
            return 0
        if cmd == "invitations":
            for r in store.invitations():
                out(
                    f"{r['n']}\t{r['kind']}\t{r['state']}\tuses {r['uses']}/{r['max_uses']}"
                    f"\tends {day(r['expires'])}\t{r['comment']}\taccounts: {' '.join(r['accounts']) or '-'}"
                )
            return 0
        if cmd == "accounts" and args[:1] == ["--name"] and len(args) == 3:
            return 0 if store.set_name(args[1], args[2]) else fail(out, f"no account {args[1]}")
        if cmd == "accounts" and not args:
            for a in store.accounts():
                out(
                    f"{a['username']}\t{a['name']}\t{a['email']}\t{a['provider']}"
                    f"\tsince {day(a['created'])}\tinvitation {a['invitation'] or '-'}"
                )
                for b in a["browsers"]:
                    state = "authorised" if b["authorised"] else "ended"
                    out(f"\tbrowser {b['n']}\t{state}\tfirst {day(b['created'])}\tlast {day(b['last_used'])}")
            return 0
        if cmd == "revoke" and len(args) == 2 and args[0] == "invitation":
            return 0 if store.revoke_invitation(int(args[1])) else fail(out, "no active invitation")
        if cmd == "revoke" and len(args) == 2 and args[0] == "browser":
            name = store.revoke_browser(int(args[1]))
            if name is None:
                return fail(out, "no authorised browser")
            out(f"browser {args[1]} revoked; the instance of {name} stops")
            return 0
        if cmd == "remove" and args[:1] == ["--invitation"] and len(args) == 2:
            names = store.accounts_of_invitation(int(args[1]))
            for name in names:
                store.remove_account(name)
            out(f"removed: {' '.join(names) or '-'}")
            return 0
        if cmd == "remove" and len(args) == 1:
            return 0 if store.remove_account(args[0]) else fail(out, f"no account {args[0]}")
    except ValueError as e:
        return fail(out, str(e))
    out(__doc__)
    return 2


def fail(out, message):
    out(f"demo-admin: {message}")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
