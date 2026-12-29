"""Explain two dated PullPrice --inventory exports offline, in integer USD cents."""
import argparse
from collections import Counter
import csv
from datetime import date, datetime, timezone
import json
import re
import sys

from watchlist import INVENTORY, AGE

EXCLUDED = {"unknown_product", "printing_mismatch", "reference_only", "regional_only",
            "retail_only", "no_quote", "too_old", "not_market", "unspecified", "invalid_date"}


def day(text):
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", text):
        raise ValueError("Use YYYY-MM-DD dates in UTC.")
    return date.fromisoformat(text)


def cents(text):
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]{1,2})?", text):
        raise ValueError("Expected a positive USD amount with at most two decimal places.")
    whole, _, fraction = text.partition(".")
    return int(whole) * 100 + int(fraction.ljust(2, "0"))


def finish(text):
    return " ".join(text.casefold().split())


def load(stream, exported):
    reader = csv.reader(stream, strict=True)
    if next(reader, None) != INVENTORY:
        raise ValueError("Expected an unmodified watchlist.py --inventory CSV header.")
    result = {}
    for fields in reader:
        if len(fields) != len(INVENTORY):
            raise ValueError(f"Wrong column count on line {reader.line_num}.")
        row = dict(zip(INVENTORY, fields))
        if not re.fullmatch("[1-9][0-9]{0,8}", row["tcgplayer_id"]) or not re.fullmatch(
                "[1-9][0-9]*", row["quantity"]):
            raise ValueError(f"Invalid product or quantity on line {reader.line_num}.")
        key = int(row["tcgplayer_id"]), finish(row["requested_printing"])
        if key in result:
            raise ValueError(f"Duplicate product and requested finish on line {reader.line_num}.")
        qty = int(row["quantity"])
        price = None
        if row["status"] == "quoted":
            price = cents(row["price_usd"])
            if (price <= 0 or row["basis"] != "market" or price * qty != cents(row["line_usd"])
                    or not 0 <= (exported - day(row["as_of"])).days <= AGE
                    or not all(row[k].strip() for k in ("game", "name", "set_code", "printing"))
                    or (key[1] and key[1] != finish(row["printing"]))):
                raise ValueError(f"Inconsistent market quote on line {reader.line_num}.")
        elif row["status"] not in EXCLUDED or row["price_usd"] or row["line_usd"]:
            raise ValueError(f"Unexpected price or status on line {reader.line_num}.")
        result[key] = dict(quantity=qty, price_cents=price, **{k: row[k] for k in (
            "status", "name", "game", "set_code", "collector_number", "printing", "as_of")})
    if not result:
        raise ValueError("No inventory rows.")
    return result


def compare(before, after, start, end):
    if not start <= end <= datetime.now(timezone.utc).date():
        raise ValueError("Use chronological export dates through today.")
    first, last = load(before, start), load(after, end)
    changes = []
    totals = Counter()
    other = Counter()
    for pid, requested in sorted(first.keys() | last.keys()):
        a, b = first.get((pid, requested)), last.get((pid, requested))
        left, right = (r["price_cents"] if r else None for r in (a, b))
        units = 0
        movement = None
        if not a or not b:
            reason = "added" if b else "removed"
        elif left is None or right is None:
            reason = ("newly_quoted" if right is not None else
                      "quote_lost" if left is not None else "unquoted")
        elif any(a[k] != b[k] for k in ("game", "name", "set_code", "collector_number", "printing")):
            reason = "identity_changed"
        elif b["as_of"] < a["as_of"]:
            reason = "date_regressed"
        else:
            reason = "comparable"
            units = min(a["quantity"], b["quantity"])
            movement = (right - left) * units
            totals["movement"] += movement
            totals["copies"] += units
        changes.append(dict(tcgplayer_id=pid, requested_printing=requested, reason=reason,
                            before=a, after=b, comparable_copies=units, price_change_cents=movement))
        for label, row in (("before", a), ("after", b)):
            if row and row["price_cents"] is not None:
                totals[label] += row["price_cents"] * row["quantity"]
                totals[label + "_copies"] += row["quantity"]
                extra = row["quantity"] - units
                if extra:
                    category = "quantity_changed" if reason == "comparable" else reason
                    sign = 1 if label == "after" else -1
                    other[category] += sign * extra * row["price_cents"]
    summary = dict(start=start.isoformat(), end=end.isoformat(), currency="USD",
                   comparable_copies=totals["copies"],
                   price_change_cents=totals["movement"] if totals["copies"] else None,
                   reasons=dict(Counter(x["reason"] for x in changes)))
    for label in ("before", "after"):
        summary[label + "_quoted_copies"] = totals[label + "_copies"]
        summary[label + "_subtotal_cents"] = totals[label] if totals[label + "_copies"] else None
    summary["other_subtotal_changes_cents"] = dict(other)
    if totals["after"] - totals["before"] != totals["movement"] + sum(other.values()):
        raise ValueError("Subtotal reconciliation failed.")
    return dict(summary=summary, rows=changes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("start", type=day, help="earlier export date in UTC")
    parser.add_argument("before")
    parser.add_argument("end", type=day, help="later export date in UTC")
    parser.add_argument("after")
    args = parser.parse_args()
    try:
        with open(args.before, encoding="utf-8-sig", newline="") as a, \
                open(args.after, encoding="utf-8-sig", newline="") as b:
            output = compare(a, b, args.start, args.end)
        print(json.dumps(output, indent=2))
    except (OSError, ValueError, csv.Error) as error:
        sys.exit(f"Comparison stopped. {error}")


if __name__ == "__main__":
    main()
