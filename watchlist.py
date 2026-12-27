"""Local TCGplayer ID watchlist. Use Python 3.10+ and PULLPRICE_KEY."""
import argparse
import csv
from datetime import date
from decimal import Decimal
import json
import os
import sys
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

BASE = "https://api.pull-price.com/v1/"
key = os.environ.get("PULLPRICE_KEY", "").strip()
if not key:
    sys.exit("Set PULLPRICE_KEY in your environment first.")

def get(path):
    for attempt in range(3):
        try:
            req = Request(BASE + path, headers={
                "Authorization": "Bearer " + key,
                "User-Agent": "PullPrice-Watchlist/1.1 (+https://api.pull-price.com/watchlist)",
                "Accept": "application/json",
            })
            with urlopen(req, timeout=30) as response:
                return json.load(response, parse_float=Decimal)
        except HTTPError as error:
            if error.code == 429 and attempt < 2:
                delay = error.headers.get("Retry-After", "61")
                if delay.isdigit() and int(delay) <= 65:
                    time.sleep(max(1, int(delay)))
                    continue
            sys.exit(f"PullPrice HTTP {error.code}. Check your key and plan limits at {BASE}me.")

def chunks(items, width):
    for i in range(0, len(items), width):
        yield items[i:i + width]

def safe(value):
    text = str(value or "").replace("\r", " ").replace("\n", " ")
    return "'" + text if text.lstrip().startswith(("=", "+", "-", "@")) else text

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("file", help="CSV with tcgplayer_id and quantity columns")
parser.add_argument("--days", type=int, choices=range(1, 91), metavar="1-90", default=90)
args = parser.parse_args()
counts = {}
with open(args.file, encoding="utf-8-sig", newline="") as src:
    for i, row in enumerate(csv.DictReader(src), 2):
        try:
            pid = int(row["tcgplayer_id"])
            qty = int(row.get("quantity") or "1")
            if not (0 < pid < 10**9 and 0 < qty <= 10**6):
                raise ValueError()
        except (ValueError, TypeError, KeyError):
            sys.exit(f"Invalid product ID or quantity on line {i}.")
        counts[pid] = counts.get(pid, 0) + qty
if not counts:
    sys.exit("No cards. Use the sample CSV headers.")
info = get("me")
plan = info["plan"]
days = min(args.days, plan["historyDays"] or 90)
size = plan["historyBatchSize"]
needed = (len(counts) + size - 1) // size
if needed > info["usage"]["remaining"]:
    sys.exit(f"Budget up to {needed} more requests. Check your monthly allowance.")
print(f'{plan["label"]} · {days} days · up to {needed} more calls before retries', file=sys.stderr)
cards = {}
for batch in chunks(list(counts), size):
    data = get("history?tcgplayer_ids=" + ",".join(map(str, batch)) + "&days=" + str(days))
    for card in data["data"]:
        cards[card["tcgplayerProductId"]] = card
out = csv.writer(sys.stdout, lineterminator="\n")
out.writerow(["tcgplayer_id", "quantity", "name", "printing", "price_usd", "basis",
              "as_of", "line_usd", "first_day", "last_day", "change_usd_per_card",
              "reference_usd", "reference_date", "reference_basis", "status"])
for pid, qty in counts.items():
    if pid not in cards:
        out.writerow([pid, qty] + [""] * 12 + ["unknown_product"])
        continue
    card = cards[pid]
    market = card["market"]
    quote = card.get("referenceQuote") or {}
    price = market["price"]
    points = card["history"]
    change = ""
    if len(points) > 1 and market["printing"] == card["printing"]:
        first, last = points[-1]["avg"], points[0]["avg"]
        if first is not None and last is not None:
            change = last - first
    status = "quoted" if price is not None else "reference_only" if quote else "no_quote"
    if price is not None and not points:
        status = "no_recent_history"
    if price is not None and market["asOf"] and (date.today() - date.fromisoformat(market["asOf"])).days > 2:
        status = "older_quote"
    out.writerow([pid, qty, safe(card["name"]), safe(market["printing"]), price,
                  market["basis"], market["asOf"], price * qty if price is not None else "",
                  points[-1]["date"] if points else "", points[0]["date"] if points else "",
                  change, quote.get("price"), quote.get("asOf"), quote.get("basis"), status])
