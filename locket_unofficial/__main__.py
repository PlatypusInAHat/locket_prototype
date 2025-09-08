import argparse
import json
import sys

from .config import Config
from .auth import Auth
from .client import LocketClient
from .errors import ApiError, AuthError


def _print_json(obj):
    print(json.dumps(obj, indent=2, ensure_ascii=False))


def main(argv=None):
    cfg = Config()
    p = argparse.ArgumentParser(prog="locket_unofficial", description="Unofficial Locket CLI (testing only)")
    sub = p.add_subparsers(dest="cmd", required=True)

    # Common auth flags
    def add_auth_flags(sp):
        sp.add_argument("--email", default=cfg.email, help="Email (or set EMAIL in .env)")
        sp.add_argument("--password", default=cfg.password, help="Password (or set PASSWORD in .env)")

    sp_login = sub.add_parser("login", help="Login and print idToken")
    add_auth_flags(sp_login)

    sp_me = sub.add_parser("me", help="Get account info")
    add_auth_flags(sp_me)

    sp_last = sub.add_parser("last-moment", help="Get latest moment")
    add_auth_flags(sp_last)
    sp_last.add_argument("--limit", type=int, default=1)

    sp_user = sub.add_parser("user", help="Get user by username")
    add_auth_flags(sp_user)
    sp_user.add_argument("--username", required=True)

    sp_change = sub.add_parser("change-name", help="Change account display name")
    add_auth_flags(sp_change)
    sp_change.add_argument("--new-name", required=True)

    args = p.parse_args(argv)

    try:
        if args.cmd in ("login", "me", "last-moment", "user", "change-name"):
            if not args.email or not args.password:
                p.error("email/password required (pass flags or set in .env)")
            token = Auth(args.email, args.password, cfg).get_token()
            if args.cmd == "login":
                print(token)
                return 0
            client = LocketClient(token, cfg)

            if args.cmd == "me":
                _print_json(client.get_account_info())
            elif args.cmd == "last-moment":
                _print_json(client.get_latest_moment(limit=args.limit))
            elif args.cmd == "user":
                _print_json(client.get_user_by_username(args.username))
            elif args.cmd == "change-name":
                _print_json(client.change_account_name(args.new_name))
            return 0

        p.print_help()
        return 1

    except (ApiError, AuthError) as e:
        print(f"Error: {e} (status={getattr(e, 'status_code', None)})", file=sys.stderr)
        if getattr(e, "payload", None):
            print(getattr(e, "payload"), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
