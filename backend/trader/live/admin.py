"""Admin command line.

  python -m trader.live.admin create-superadmin <user-id>     # prompts for the password
  python -m trader.live.admin invite [--days 7] [--note text]  # prints a one-time invite code
  python -m trader.live.admin users                            # lists users
  python -m trader.live.admin reset-password <user-id>
"""
import argparse
import getpass
import os
import sys

from trader.live.auth import Auth, AuthError
from trader.live.store import Store


def main(argv=None):
    ap = argparse.ArgumentParser(prog="trader.live.admin")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("create-superadmin"); c.add_argument("username")
    i = sub.add_parser("invite"); i.add_argument("--days", type=int, default=7); i.add_argument("--note", default="")
    sub.add_parser("users")
    r = sub.add_parser("reset-password"); r.add_argument("username")
    a = ap.parse_args(argv)
    auth = Auth(Store(os.environ.get("KX_DB")))
    try:
        if a.cmd == "create-superadmin":
            pw = getpass.getpass("Password (min 8 chars): ")
            if pw != getpass.getpass("Repeat password: "):
                sys.exit("Passwords do not match.")
            auth.create_user(a.username, pw, "super_admin")
            print(f"Super admin '{a.username}' created.")
        elif a.cmd == "invite":
            admins = [u for u in auth.users() if u["role"] == "super_admin"]
            if not admins:
                sys.exit("Create a super admin first.")
            inv = auth.create_invite(admins[0]["username"], a.days, a.note)
            print(f"Invite code: {inv['code']} (valid {a.days} days)")
        elif a.cmd == "users":
            for u in auth.users():
                print(f"{u['username']:20s} {u['role']:12s} {'active' if u['active'] else 'disabled'}")
        elif a.cmd == "reset-password":
            pw = getpass.getpass("New password (min 8 chars): ")
            auth.set_password(a.username, pw)
            print("Password updated; existing sessions were signed out.")
    except AuthError as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main()
