"""Find cards by collector number and get USD quotes. Python 3.10+, standard library only."""
import argparse
from datetime import date, datetime, timezone
from decimal import Decimal
from http.client import HTTPException, HTTPSConnection
import json
import os
import random
import re
import sys
import time
from typing import Iterable
from urllib.parse import urlencode


class PullPriceError(RuntimeError):
    """A complete set of results could not be verified."""


def _token(key):
    token = os.getenv("PULLPRICE_KEY") if key is None else key
    if not isinstance(token, str) or not token or not token.isascii() or not token.isprintable() or " " in token:
        raise ValueError("Set PULLPRICE_KEY on your server.")
    return token


def _request(path, key):
    headers = {"Authorization": "Bearer " + key, "Accept": "application/json",
               "User-Agent": "PullPrice-Python-Example/1.0"}
    for attempt in range(3):
        conn = HTTPSConnection("api.pull-price.com", timeout=20)
        try:
            conn.request("GET", path, headers=headers)
            response = conn.getresponse()
            status = response.status
            if status == 200:
                return json.load(response, parse_float=Decimal)
            hint = response.getheader("Retry-After")
            burst = (status == 429 and hint is not None
                     and response.getheader("X-Quota-Remaining") != "0")
            if attempt == 2 or not (burst or status in (502, 503, 504)):
                raise PullPriceError(f"PullPrice HTTP {status}. Check your key and limits.")
            if hint is not None and (not re.fullmatch(r"[0-9]{1,3}", hint) or int(hint) > 65):
                raise PullPriceError(f"PullPrice HTTP {status}. Retry later.")
            delay = max(int(hint or 0), 2 ** attempt)
        except (OSError, HTTPException, ValueError):
            raise PullPriceError("Failed to read PullPrice JSON over HTTPS.") from None
        finally:
            conn.close()
        time.sleep(delay + random.random() / 4)


def _check(batch, ids, market_only, days, today):
    failure = PullPriceError("Unexpected quote response. No partial results returned.")
    if not isinstance(batch, dict) or batch.get("currency") != "USD":
        raise failure
    if batch.get("marketOnly") is not market_only or batch.get("maxAgeDays") != days:
        raise failure
    rows, missing = batch.get("data"), batch.get("missing")
    if not isinstance(rows, list) or not isinstance(missing, list) or batch.get("total") != len(rows):
        raise failure
    found = {}
    quoted = 0
    for row in rows:
        pid = row.get("tcgplayerProductId") if isinstance(row, dict) else None
        if type(pid) is not int or pid not in ids or pid in found or "price" not in row:
            raise failure
        status = row.get("status")
        if status == "quoted":
            try:
                age = (today - date.fromisoformat(row["asOf"])).days
            except (ValueError, TypeError, KeyError):
                raise failure from None
            price = row["price"]
            allowed = ("market",) if market_only else ("market", "low_ask", "mid_ask")
            if (row.get("basis") not in allowed or not 0 <= age <= days or
                    not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", row["asOf"]) or
                    type(price) not in (int, Decimal) or price <= 0 or
                    price != row.get("sourcePrice")):
                raise failure
            row = dict(row, price=Decimal(price))
            quoted += 1
        elif not isinstance(status, str) or not status or row["price"] is not None:
            raise failure
        found[pid] = row
    if quoted != batch.get("quoted"):
        raise failure
    for pid in missing:
        if type(pid) is not int or pid not in ids or pid in found:
            raise failure
        found[pid] = {"tcgplayerProductId": pid, "status": "unknown_product", "price": None}
    if len(found) != len(ids):
        raise failure
    return [found[pid] for pid in ids]


def find_printings(game: str, set_code: str, collector_number: str, *,
                   key: str | None = None) -> list[dict]:
    """Return every matching catalog record, including variants and unpriced cards.

    Pass codes exactly as published, and a string such as "004/102" to keep
    leading zeros. A match is not a price. Select a product before get_quotes.
    """
    for field, length in ((game, 64), (set_code, 64), (collector_number, 50)):
        if (not isinstance(field, str) or not 1 <= len(field) <= length
                or field.strip() != field or not field.isprintable()):
            raise ValueError("Use nonempty game, set and collector number strings.")
    token = _token(key)
    total = None
    rows = []
    seen = set()
    for page in range(1, 11):
        params = urlencode({"game": game, "set": set_code, "collector_number": collector_number,
                            "limit": 100, "page": page})
        data = _request("/v1/search?" + params, token)
        if (not isinstance(data, dict) or data.get("page") != page or data.get("limit") != 100
                or type(data.get("total")) is not int or not 0 <= data["total"] <= 1000
                or not isinstance(data.get("data"), list)):
            raise PullPriceError("Unexpected search response or too many results.")
        if total is None:
            total = data["total"]
        if data["total"] != total or len(data["data"]) != min(100, total - len(rows)):
            raise PullPriceError("Search changed during paging. Retry the lookup.")
        for row in data["data"]:
            if (not isinstance(row, dict) or not isinstance(row.get("id"), str)
                    or not row["id"] or row["id"] in seen or row.get("game") != game
                    or not isinstance(row.get("set"), dict) or row["set"].get("code") != set_code
                    or not isinstance(row.get("collectorNumber"), str)
                    or row["collectorNumber"].casefold() != collector_number.casefold()
                    or not isinstance(row.get("name"), str) or not isinstance(row.get("prices"), list)
                    or any(not isinstance(p, dict) or not isinstance(p.get("printing"), str)
                           for p in row["prices"])):
                raise PullPriceError("Unexpected printing. No partial result returned.")
            pid = row.get("tcgplayerProductId")
            if pid is not None and (type(pid) is not int or not 0 < pid < 10**9):
                raise PullPriceError("Invalid product ID.")
            seen.add(row["id"])
            rows.append(row)
        if len(rows) == total:
            return rows
    raise PullPriceError("Incomplete search results.")


def get_quotes(products: Iterable[int | str], *, max_age_days: int = 7,
               market_only: bool = True, key: str | None = None) -> list[dict]:
    """One result per distinct ID, in input order. Price is USD or None.

    Use the price field for calculations. sourcePrice can include excluded asks
    or old observations. A failed batch raises instead of returning a partial list.
    """
    if type(max_age_days) is not int or not 0 <= max_age_days <= 3650 or type(market_only) is not bool:
        raise ValueError("Use a whole age from 0 to 3650 and a boolean market_only.")
    if isinstance(products, (str, bytes)):
        raise ValueError("Pass an iterable of product IDs, such as [517045].")
    unique = {}
    for pid in products:
        if (type(pid) not in (int, str) or not re.fullmatch(r"[0-9]{1,9}", str(pid))
                or int(pid) == 0):
            raise ValueError("Expected positive numeric TCGplayer IDs of up to nine digits.")
        unique[int(pid)] = None
    if not unique:
        return []
    token = _token(key)
    ids = list(unique)
    today = datetime.now(timezone.utc).date()
    result = []
    for start in range(0, len(ids), 100):
        group = ids[start:start + 100]
        path = ("/v1/quotes?tcgplayer_ids=" + ",".join(map(str, group))
                + f"&max_age_days={max_age_days}&market_only={str(market_only).lower()}")
        batch = _request(path, token)
        # Never mix two UTC age cutoffs in one list.
        if datetime.now(timezone.utc).date() != today:
            raise PullPriceError("UTC date changed during refresh. Run again for today's prices.")
        result.extend(_check(batch, group, market_only, max_age_days, today))
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("products", nargs="*", help="One or more numeric TCGplayer IDs")
    cli.add_argument("--find", nargs=3, metavar=("GAME", "SET", "NUMBER"),
                     help="List matching printings by their exact collector number")
    cli.add_argument("--max-age-days", type=int, help="Maximum age in UTC days (default 7)")
    cli.add_argument("--include-asks", action="store_true", help="Include low or mid listings")
    args = cli.parse_args()
    try:
        if args.find:
            if args.products or args.include_asks or args.max_age_days is not None:
                cli.error("Use --find by itself, then quote a chosen product ID.")
            matches = find_printings(*args.find)
            if not matches:
                print("No matches. Check the game, set code and leading zeros.")
            for card in matches:
                finishes = ", ".join(p["printing"] for p in card["prices"])
                print(card.get("tcgplayerProductId") or "no product ID", card["name"],
                      card["collectorNumber"], finishes or "no printing prices", sep="\t")
            sys.exit(0)
        if not args.products:
            cli.error("Supply product IDs or --find GAME SET NUMBER.")
        quotes = get_quotes(args.products, max_age_days=7 if args.max_age_days is None else args.max_age_days,
                            market_only=not args.include_asks)
    except (ValueError, PullPriceError) as error:
        sys.exit(str(error))
    for row in quotes:
        price = row["price"]
        amount = f'{price:.2f} USD ({row["basis"]})' if price is not None else row["status"]
        print(row["tcgplayerProductId"], row.get("name", ""), row.get("printing") or "",
              amount, row.get("asOf") or "", sep="\t")
