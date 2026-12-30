"""Estimate market coverage by game or summarize a PullPrice inventory export offline."""
import argparse
from collections import Counter
import csv
from pathlib import Path
import re

SNAPSHOT = Path(__file__).with_name("quote-coverage-2026-12-30.csv")
UNPRICED = {"printing_mismatch", "reference_only", "no_quote", "regional_only",
            "too_old", "not_market", "invalid_date", "unspecified", "retail_only",
            "unknown_product"}


def positive(text):
    if not re.fullmatch(r"[1-9][0-9]{0,8}", text or ""):
        raise ValueError("Use a positive count of up to nine digits.")
    return int(text)


CATEGORIES = ("market", "low_ask", "mid_ask", "too_old", "invalid_date",
              "unspecified", "archive_only", "no_tcgplayer_usd")


def _catalog(src):
    games = {}
    stamp = None
    for row in csv.DictReader(src):
        game = row.get("game")
        stamp = stamp or row.get("measured_utc")
        if not game or game in games or not stamp or row.get("measured_utc") != stamp:
            raise ValueError("Duplicate game or inconsistent snapshot time.")
        size = positive(row.get("distinct_products"))
        values = {}
        for category in CATEGORIES:
            value = row.get(category)
            if not re.fullmatch(r"0|[1-9][0-9]{0,8}", value or ""):
                raise ValueError(f"Invalid {category} count for {game}.")
            values[category] = int(value)
        if sum(values.values()) != size:
            raise ValueError(f"Inconsistent coverage totals for {game}.")
        games[game] = (size, values)
    return stamp, games


def estimate(args, *, breakdown=False):
    with SNAPSHOT.open(encoding="utf-8-sig", newline="") as src:
        stamp, games = _catalog(src)
    counts = {}
    for arg in args:
        game, _, number = arg.partition("=")
        if game not in games or game in counts:
            raise ValueError("Use each game code once. See the game column in " + SNAPSHOT.name)
        counts[game] = positive(number)
    expected = 0
    details = {}
    for game, count in counts.items():
        size, values = games[game]
        if count > size:
            raise ValueError(f"{game} has only {size:,} distinct products in this snapshot.")
        expected += count * values["market"] / size
        if breakdown:
            details[game] = {
                "distinct_products": count,
                "catalog_benchmark_percent": round(100 * values["market"] / size, 2),
                "estimated_products_by_status": {
                    key: round(count * value / size, 2) for key, value in values.items()
                },
            }
    total = sum(counts.values())
    if not total:
        raise ValueError("Supply at least one game and product count.")
    result = {"snapshot_utc": stamp, "distinct_products": total,
            "catalog_benchmark_percent": round(100 * expected / total, 2),
            "estimated_market_products": round(expected, 1),
            "quote_batches_at_100_ids": (total + 99) // 100}
    if breakdown:
        result["by_game"] = details
    return result


def summarize(src):
    reader = csv.DictReader(src)
    fields = reader.fieldnames or []
    required = {"quantity", "status", "basis", "price_usd", "requested_printing", "printing", "game"}
    if not required.issubset(fields) or len(set(fields)) != len(fields):
        raise ValueError("Use an unmodified watchlist.py --inventory export.")
    counts = Counter()
    by_game = {}
    rows = matched = 0
    for row in reader:
        if None in row or None in row.values():
            raise ValueError(f"Incomplete inventory on line {reader.line_num}.")
        status = row["status"]
        if status == "quoted":
            wanted, actual = ((" ".join(row[k].split())).casefold()
                              for k in ("requested_printing", "printing"))
            if (row["basis"] != "market" or (wanted and wanted != actual)
                    or not re.fullmatch(r"[0-9]{1,12}(?:[.][0-9]{1,2})?", row["price_usd"])
                    or int(row["price_usd"].replace(".", "")) == 0):
                raise ValueError(f"Inconsistent quote on line {reader.line_num}.")
            matched += 1
        elif status not in UNPRICED or row["price_usd"]:
            raise ValueError(f"Inconsistent status on line {reader.line_num}.")
        game = row["game"] or "unknown"
        if not re.fullmatch(r"[a-z0-9-]+", game):
            raise ValueError(f"Invalid game on line {reader.line_num}.")
        copies = positive(row["quantity"])
        counts[status] += copies
        by_game.setdefault(game, Counter())[status] += copies
        rows += 1
    if not rows:
        raise ValueError("Empty inventory.")
    total = sum(counts.values())
    return {"rows": rows, "quoted_rows": matched, "copies": total,
            "quoted_copies": counts["quoted"],
            "copy_coverage_percent": round(100 * counts["quoted"] / total, 2),
            "copies_by_game_and_status": by_game,
            "unpriced_copies_by_status": {k: v for k, v in counts.items() if k != "quoted"}}


if __name__ == "__main__":
    import json
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mix", nargs="*", metavar="GAME=PRODUCTS")
    parser.add_argument("--report", type=Path, help="watchlist.py --inventory output CSV")
    parser.add_argument("--breakdown", action="store_true", help="Show estimated products by game and price status")
    args = parser.parse_args()
    if args.breakdown and args.report:
        parser.error("--breakdown requires a game mix.")
    if bool(args.mix) == bool(args.report):
        parser.error("Choose a game mix or --report FILE.")
    try:
        if args.report:
            with args.report.open(encoding="utf-8-sig", newline="") as src:
                result = summarize(src)
        else:
            result = estimate(args.mix, breakdown=args.breakdown)
    except (ValueError, OSError, csv.Error) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))
