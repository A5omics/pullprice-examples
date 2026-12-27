"""Python 3.10+. Print candidate history for one matched printing. Writes no database rows."""
import argparse
from datetime import date
from decimal import Decimal
import json
import os
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, HTTPRedirectHandler, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def backfill(card, *, product, game, set_name, printing, since, before, existing):
    # 'before' is exclusive. Existing means dates already present for this exact printing.
    if not all((product, game, set_name, printing)) or (
        card.get("tcgplayerProductId"), card.get("game"), card.get("setName"), card.get("printing")
    ) != (product, game, set_name, printing):
        raise ValueError("Expected an exact game, set, product and printing match.")
    saved = set(existing)
    candidates = []
    for row in card["history"]:
        day = date.fromisoformat(row["date"])
        price = row.get("avg")
        if not since <= day < before or day in saved or row.get("observed") is not True:
            continue
        if price is None or price <= 0:
            continue
        saved.add(day)
        candidates.append({
            "product": product, "game": game, "set": set_name, "printing": printing,
            "date": day.isoformat(), "usd": str(price), "source": "pullprice_history",
            "backfilled": True, "observed": True,
        })
    return sorted(candidates, key=lambda r: r["date"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("product", type=int)
    parser.add_argument("--game", required=True)
    parser.add_argument("--set", dest="set_name", required=True)
    parser.add_argument("--printing", required=True)
    parser.add_argument("--since", type=date.fromisoformat, required=True)
    parser.add_argument("--before", type=date.fromisoformat, required=True)
    parser.add_argument("--existing", type=date.fromisoformat, action="append", default=[])
    args = parser.parse_args()
    if not 1 <= args.product <= 999999999 or args.before <= args.since:
        parser.error("Check the product ID and date range.")
    key = os.environ.get("PULLPRICE_KEY", "").strip()
    if not key:
        parser.error("Set PULLPRICE_KEY first.")
    route = f"https://api.pull-price.com/v1/history?tcgplayer_ids={args.product}&days=90"
    request = Request(route, headers={"Authorization": "Bearer " + key, "User-Agent": "PullPrice-Backfill/1.0"})
    try:
        with build_opener(NoRedirect).open(request, timeout=30) as response:
            result = json.load(response, parse_float=Decimal)
    except HTTPError as error:
        sys.exit(f"PullPrice returned HTTP {error.code}.")
    except URLError:
        sys.exit("Cannot reach PullPrice.")
    if result["currency"] != "USD" or result["lane"] != "raw" or len(result["data"]) != 1:
        sys.exit("No matching USD product history.")
    try:
        rows = backfill(result["data"][0], **vars(args))
    except ValueError as error:
        sys.exit(str(error))
    print(json.dumps({"window_days": result["days"], "candidates": rows}, indent=2))


if __name__ == "__main__":
    main()
