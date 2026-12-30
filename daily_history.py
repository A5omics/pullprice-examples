"""Export observed USD averages to CSV from a PullPrice inventory. Python 3.10+."""
import argparse
import csv
import io
import json
import sys
from pathlib import Path

import uuid_history


def export(cards, days=30):
    if not isinstance(cards, list) or not cards or not all(isinstance(c, dict) for c in cards):
        raise ValueError("Supply a nonempty inventory.")
    # Check local labels before using quota. Do not emit spreadsheet formulas.
    for card in cards:
        label = card.get("printing")
        if (not isinstance(label, str) or not label or label[0] in "=+-@" or not label.isprintable()):
            raise ValueError("Check the printing.")
    series = uuid_history.history(cards, days=days)
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["card_id", "expected_printing", "days_returned", "window_limited",
                     "status", "date_utc", "observed", "observed_avg_usd"])
    labels = {c["cardId"].lower(): c["printing"] for c in cards}
    for row in series:
        uid = row["cardId"]
        prefix = [uid, labels[uid], row["days"], int(row["windowLimited"]), row["status"]]
        if not row["points"]:
            writer.writerow(prefix + [None, None, None])
        for point in row["points"]:
            observed = point["observed"]
            writer.writerow(prefix + [point["date"], int(observed), point["avg"] if observed else None])
    return out.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory")
    parser.add_argument("--days", type=int, default=30, choices=range(1, 91), metavar="1-90")
    parser.add_argument("--save", help="Write to a new file instead of stdout")
    args = parser.parse_args()
    try:
        with open(args.inventory, encoding="utf-8") as src:
            cards = json.load(src)
        if args.save is None:
            sys.stdout.write(export(cards, args.days))
        else:
            if Path(args.save).exists():
                raise FileExistsError()
            data = export(cards, args.days)
            with open(args.save, "x", encoding="utf-8", newline="") as dest:
                dest.write(data)
    except FileExistsError:
        parser.exit(1, "Choose a new CSV filename. Existing file left unchanged.\n")
    except (ValueError, OSError, uuid_history.api.PullPriceError):
        parser.exit(1, "Check the inventory, PULLPRICE_KEY, quota, response and output path.\n")


if __name__ == "__main__":
    main()
