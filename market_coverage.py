"""Estimate market coverage by game or summarize a PullPrice inventory export offline."""
import argparse
from collections import Counter
import csv
from decimal import Decimal
from pathlib import Path
import re

SNAPSHOT = Path(__file__).with_name("quote-coverage-2027-01-02.csv")
REASONS = {
    "printing_mismatch": ("The requested finish did not match the returned printing.",
                          "Check the set, collector number and finish before changing the product ID."),
    "reference_only": ("Only an archived price is available.", "Keep the dated reference separate and retry for a current quote later."),
    "no_quote": ("No qualifying price was returned.", "Confirm the product ID and check coverage for this game."),
    "regional_only": ("Only a regional reference is available.", "Keep the EUR trend separate from the USD total."),
    "retail_only": ("Only a retailer reference is available.", "Check its store, date and finish separately from market prices."),
    "too_old": ("The price exceeds the chosen age limit.", "Check the observation date and retry after the next feed update."),
    "not_market": ("A listing was excluded by the market filter.", "Show asking prices separately if needed."),
    "invalid_date": ("The observation date failed validation.", "Leave this amount blank and recheck the source date."),
    "unspecified": ("The price basis is unconfirmed.", "Wait for a confirmed price basis before using this value."),
    "unknown_product": ("This product ID was not found.", "Look up the card by game, set and collector number in the finder."),
}
UNPRICED = set(REASONS)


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


def summarize(src, *, explain=False):
    issues = []
    reader = csv.DictReader(src)
    fields = reader.fieldnames or []
    required = {"quantity", "status", "basis", "price_usd", "requested_printing", "printing", "game"}
    if explain:
        required.add("tcgplayer_id")
    if not required.issubset(fields) or len(set(fields)) != len(fields):
        raise ValueError("Use an unmodified watchlist.py --inventory export.")
    counts = Counter()
    by_game = {}
    rows = matched = subtotal = 0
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
            cents = int(Decimal(row["price_usd"]) * 100) * positive(row["quantity"])
            subtotal += cents
        elif status not in UNPRICED or row["price_usd"]:
            raise ValueError(f"Inconsistent status on line {reader.line_num}.")
        game = row["game"] or "unknown"
        if not re.fullmatch(r"[a-z0-9-]+", game):
            raise ValueError(f"Invalid game on line {reader.line_num}.")
        copies = positive(row["quantity"])
        if explain:
            product = positive(row["tcgplayer_id"])
            if status != "quoted":
                reason, action = REASONS[status]
                if status == "regional_only" and row.get("retail_usd_by_source_and_finish"):
                    reason = "This product has an EUR trend and USD retail offers but no USD market quote."
                    action = "Check the EUR trend and store prices by date and finish separately from market value."
                issues.append({"csv_line": reader.line_num, "tcgplayer_id": product,
                               "game": game, "copies": copies, "status": status,
                               "reason": reason, "next_step": action})
        counts[status] += copies
        by_game.setdefault(game, Counter())[status] += copies
        rows += 1
    if not rows:
        raise ValueError("Empty inventory.")
    total = sum(counts.values())
    return {**({"unpriced_rows": issues} if explain else {}), "rows": rows, "quoted_rows": matched, "copies": total,
            "market_subtotal_usd_cents": subtotal if matched else None,
            "market_total_usd_cents": subtotal if matched == rows else None,
            "quoted_copies": counts["quoted"],
            "copy_coverage_percent": round(100 * counts["quoted"] / total, 2),
            "copies_by_game_and_status": by_game,
            "unpriced_copies_by_status": {k: v for k, v in counts.items() if k != "quoted"}}


if __name__ == "__main__":
    import json
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mix", nargs="*", metavar="GAME=PRODUCTS")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--sample", action="store_true", help="Value the bundled December 29, 2026 inventory offline")
    mode.add_argument("--report", type=Path, help="watchlist.py --inventory output CSV")
    parser.add_argument("--breakdown", action="store_true", help="Show estimated products by game and price status")
    parser.add_argument("--explain", action="store_true", help="Explain each unpriced inventory row offline")
    args = parser.parse_args()
    if args.sample:
        args.report = Path(__file__).with_name("snapshots") / "inventory-2026-12-29.csv"
        args.explain = True
    if args.explain and not args.report:
        parser.error("--explain requires --report FILE.")
    if args.breakdown and args.report:
        parser.error("--breakdown requires a game mix.")
    if bool(args.mix) == bool(args.report):
        parser.error("Choose a game mix or --report FILE.")
    try:
        if args.report:
            with args.report.open(encoding="utf-8-sig", newline="") as src:
                result = summarize(src, explain=args.explain)
                if args.sample:
                    result["sample_export_date"] = "2026-12-29"
        else:
            result = estimate(args.mix, breakdown=args.breakdown)
    except (ValueError, OSError, csv.Error) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))
