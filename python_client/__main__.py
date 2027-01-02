"""PullPrice card prices and history. Start with pullprice sample without a key."""
import argparse
import csv
import http.client
import json
import re
import sys

from . import PullPriceError, find_printings, get_history, get_quotes, get_sample_history
from ._quickstart import OutsideSample, compare


def sample(ids):
    """Check only public sets. Never fall back to a metered call."""
    values = " ".join(map(str, ids))
    try:
        report = compare(products=ids)
        signup = report.pop("history")["signup"]
        report["status"] = "matched"
    except OutsideSample as exc:
        report = exc.report
        signup = report.pop("api")["signup"]
        report["next"] = "Outside the seven public sets. No prices returned. Verify the IDs in the finder."
    report["api"] = {
        "signup": signup,
        "prices": "pullprice quotes " + values,
        "history": "pullprice history --days 30 --observed-only " + values,
        "setup": "Set PULLPRICE_KEY locally. Check each printing and date. Daily averages can include listings.",
    }
    return report


def _product(value):
    if not re.fullmatch(r"[1-9][0-9]{0,8}", value):
        raise argparse.ArgumentTypeError("Use a positive TCGplayer product ID of up to nine digits.")
    return int(value)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, prog="pullprice", allow_abbrev=False)
    commands = parser.add_subparsers(dest="action", required=True)
    for cmd, help_text in [
        ("sample", "Check 1–10 IDs in seven public sets without a key"),
        ("quotes", "Get USD market quotes, up to 100 IDs per request"),
        ("history", "Get daily averages, including listings when available"),
    ]:
        sub = commands.add_parser(cmd, help=help_text, allow_abbrev=False)
        sub.add_argument("ids", nargs="*" if cmd == "sample" else "+", type=_product, metavar="ID")
        if cmd == "history":
            sub.add_argument("--days", type=int, default=30)
            sub.add_argument("--observed-only", action="store_true", help="Exclude carried prices")
    commands.add_parser("sample-history", help="Two fixed 30-day charts without a key", allow_abbrev=False)
    find = commands.add_parser("find", help="List matching printings by game, set and collector number")
    for field in ("game", "set", "number"):
        find.add_argument(field)
    args = parser.parse_args(argv)
    try:
        if args.action == "sample":
            result = sample(args.ids or [517045, 630870])
        elif args.action == "sample-history":
            result = get_sample_history()
        elif args.action == "quotes":
            result = get_quotes(args.ids)
        elif args.action == "history":
            result = get_history(args.ids, days=args.days, observed_only=args.observed_only)
        else:
            result = find_printings(args.game, args.set, args.number)
    except (PullPriceError, ValueError, OSError, http.client.HTTPException, csv.Error) as exc:
        parser.exit(1, f"PullPrice lookup failed. {exc}\n")
    print(json.dumps(result, indent=2, default=str))
    return int(args.action == "sample" and result["status"] == "outside_sample")


if __name__ == "__main__":
    sys.exit(main())
