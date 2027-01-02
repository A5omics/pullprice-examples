"""Compare two exact printings on shared observed UTC dates. Python 3.10+."""
import argparse
import csv
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
import re

from pullprice import get_history, PullPriceError


def validate(cards):
    if not isinstance(cards, list) or len(cards) != 2:
        raise ValueError("Supply exactly two inventory rows in comparison order.")
    for c in cards:
        if (not isinstance(c, dict) or type(c.get("productId")) is not int
                or not 0 < c["productId"] < 10**9
                or not isinstance(c.get("cardId"), str)
                or not re.fullmatch(r"[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}", c["cardId"])
                or any(not isinstance(c.get(k), str) or not c[k].strip() for k in ("game", "printing"))):
            raise ValueError("Check productId, lowercase cardId, game and printing.")
    if any(cards[0][k] == cards[1][k] for k in ("productId", "cardId")):
        raise ValueError("Choose distinct cards and products.")


def align(cards, series):
    left, right = series
    dates = sorted(left.keys() & right.keys())
    return {
        "products": [c["productId"] for c in cards],
        "observedDaysWithAverage": [len(left), len(right)],
        "sharedDays": len(dates),
        "daily": [{"date": d, "firstUsd": str(left[d]), "secondUsd": str(right[d]),
                   "secondMinusFirstUsd": str(right[d] - left[d])} for d in dates]
    }


def compare(cards):
    validate(cards)
    rows = get_history([c["productId"] for c in cards], days=30, observed_only=True)
    series = []
    for c, row in zip(cards, rows, strict=True):
        if (row.get("tcgplayerProductId") != c["productId"]
                or any(row.get(k) != c[k] for k in ("cardId", "game", "printing"))):
            raise ValueError("Product unavailable or identity changed. Recheck both printings.")
        series.append({p["date"]: p["usd"] for p in row["points"]
                       if p["observed"] and p["usd"] is not None})
    return align(cards, series)


def sample():
    root = Path(__file__).parent
    cards = json.loads((root / "dodrio.json").read_text(encoding="utf8"))
    validate(cards)
    by_id = {c["cardId"]: {} for c in cards}
    with (root / "snapshots/dodrio-2026-12-30.csv").open(encoding="utf8", newline="") as f:
        for row in csv.DictReader(f):
            if row["observed"] == "1" and row["observed_avg_usd"]:
                by_id[row["card_id"]][row["date_utc"]] = Decimal(row["observed_avg_usd"])
    return align(cards, by_id.values())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--sample", action="store_true", help="Read the bundled Dodrio CSV offline")
    mode.add_argument("--inventory", type=Path, help="Fetch both products with PULLPRICE_KEY")
    args = parser.parse_args()
    try:
        result = sample() if args.sample else compare(json.loads(args.inventory.read_text(encoding="utf8")))
    except (ValueError, OSError, PullPriceError, KeyError, InvalidOperation) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))
