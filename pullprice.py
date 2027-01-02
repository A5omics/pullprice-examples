"""Find cards, get USD quotes and chart price history. Python 3.10+, standard library only."""
import argparse
from contextlib import contextmanager
from functools import partial
from datetime import date, datetime, timezone
from decimal import Decimal
from http.client import HTTPException, HTTPSConnection
import gzip
import json
import zlib
import os
import random
import re
import sys
import time
from typing import Iterable
from urllib.parse import urlencode


CONDITIONAL_JSON = True


class PullPriceError(RuntimeError):
    """A complete set of results could not be verified."""


def _token(key):
    token = os.getenv("PULLPRICE_KEY") if key is None else key
    if not isinstance(token, str) or not token or not token.isascii() or not token.isprintable() or " " in token:
        raise ValueError("Set PULLPRICE_KEY on your server.")
    return token


@contextmanager
def _batch_reader(multiple):
    """Reuse TLS only within a single lookup. Never pool across keys or callers."""
    if not multiple:
        yield _request
        return
    conn = HTTPSConnection("api.pull-price.com", timeout=20)
    try:
        yield partial(_request, connection=conn)
    finally:
        conn.close()


def _request(path, key, *, validator=None, raw=False, connection=None):
    headers = {"Accept": "application/json", "Accept-Encoding": "gzip",
               "User-Agent": "PullPrice-Python-Example/1.1"}
    if key is None:
        if path != "/examples/history.json":
            raise ValueError("Only the fixed history sample is public.")
    else:
        headers["Authorization"] = "Bearer " + key
    if validator is not None:
        if not raw or not re.fullmatch(r'W/"[A-Za-z0-9+/]{43}="', validator):
            raise ValueError("Invalid response validator.")
        headers["If-None-Match"] = validator
    for attempt in range(3):
        conn = connection if connection is not None else HTTPSConnection("api.pull-price.com", timeout=20)
        try:
            conn.request("GET", path, headers=headers)
            response = conn.getresponse()
            status = response.status
            if status == 304 and validator is not None:
                if response.getheader("ETag") != validator:
                    raise PullPriceError("Unexpected validator on unchanged response.")
                return None, validator
            if status == 200:
                encoding = (response.getheader("Content-Encoding") or "identity").strip().lower()
                if encoding == "gzip":
                    with gzip.GzipFile(fileobj=response, mode="rb") as body:
                        if raw:
                            return body.read(), response.getheader("ETag")
                        return json.load(body, parse_float=Decimal)
                if encoding != "identity":
                    raise ValueError("Unsupported response encoding")
                if raw:
                    return response.read(), response.getheader("ETag")
                return json.load(response, parse_float=Decimal)
            hint = response.getheader("Retry-After")
            burst = (status == 429 and hint is not None
                     and response.getheader("X-Quota-Remaining") != "0")
            if attempt == 2 or not (burst or status in (502, 503, 504)):
                raise PullPriceError(f"PullPrice HTTP {status}. Check your key and limits.")
            if hint is not None and (not re.fullmatch(r"[0-9]{1,3}", hint) or int(hint) > 65):
                raise PullPriceError(f"PullPrice HTTP {status}. Retry later.")
            delay = max(int(hint or 0), 2 ** attempt)
        except (OSError, HTTPException, ValueError, EOFError, zlib.error):
            raise PullPriceError("Failed to read PullPrice JSON over HTTPS.") from None
        finally:
            if connection is None:
                conn.close()
        # Retry responses may have unread bodies. Discard the socket before
        # sleeping. HTTPSConnection opens a fresh socket on the next request.
        if connection is not None:
            connection.close()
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
    with _batch_reader(True) as read:
        for page in range(1, 11):
            params = urlencode({"game": game, "set": set_code, "collector_number": collector_number,
                                "limit": 100, "page": page})
            data = read("/v1/search?" + params, token)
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


def _products(products):
    if isinstance(products, (str, bytes)):
        raise ValueError("Pass an iterable of product IDs, such as [517045].")
    unique = {}
    for pid in products:
        if (type(pid) not in (int, str) or not re.fullmatch(r"[0-9]{1,9}", str(pid))
                or int(pid) == 0):
            raise ValueError("Expected positive numeric TCGplayer IDs of up to nine digits.")
        unique[int(pid)] = None
    return list(unique)


def _day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[1-9][0-9]{3}-[0-9]{2}-[0-9]{2}", value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _history_rows(batch, ids, days, since, observed_only):
    failure = PullPriceError("Unexpected history response. No partial results returned.")
    if (not isinstance(batch, dict) or batch.get("currency") != "USD" or batch.get("lane") != "raw"
            or type(batch.get("days")) is not int or batch["days"] not in (days, min(days, 30))
            or not isinstance(batch.get("data"), list) or not isinstance(batch.get("missing"), list)):
        raise failure

    def amount(value):
        if value is None:
            return None
        if type(value) not in (int, Decimal) or not Decimal(value).is_finite() or value <= 0:
            raise failure
        return Decimal(value)

    found = {}
    for row in batch["data"]:
        pid = row.get("tcgplayerProductId") if isinstance(row, dict) else None
        if type(pid) is not int or pid not in ids or pid in found or not isinstance(row.get("history"), list):
            raise failure
        market = row.get("market")
        if not isinstance(market, dict) or market.get("currency") != "USD" or "price" not in market:
            raise failure
        price = amount(market["price"])
        reference = row.get("referenceQuote")
        regional = row.get("regionalQuote")
        retail = row.get("retailReference")
        if retail is not None:
            if (price is not None or reference or not isinstance(retail, dict)
                    or retail.get("currency") != "USD" or retail.get("basis") != "retail"
                    or not _day(retail.get("asOf")) or not isinstance(retail.get("prices"), list)
                    or not retail["prices"]):
                raise failure
            for entry in retail["prices"]:
                if (not isinstance(entry, dict) or not isinstance(entry.get("source"), str)
                        or not entry["source"] or entry.get("finish") not in ("nonfoil", "foil")
                        or amount(entry.get("price")) is None):
                    raise failure
        status = ("quoted" if price is not None else "reference_only" if reference
                  else "regional_only" if regional else "retail_only" if retail else "no_quote")
        points = []
        previous = None
        for point in row["history"]:
            day = point.get("date") if isinstance(point, dict) else None
            if (not _day(day) or (previous and day >= previous) or (since and day < since)
                    or type(point.get("observed")) is not bool or (observed_only and not point["observed"])
                    or "avg" not in point):
                raise failure
            points.append({"date": day, "usd": amount(point["avg"]), "observed": point["observed"]})
            previous = day
        points.reverse()
        found[pid] = {"tcgplayerProductId": pid, "cardId": row.get("id"), "game": row.get("game"),
                      "name": row.get("name"), "printing": row.get("printing"), "status": status,
                      "market": dict(market, price=price), "referenceQuote": reference, "points": points}
        if regional:
            found[pid]["regionalQuote"] = regional
        if retail:
            found[pid]["retailReference"] = retail
    for pid in batch["missing"]:
        if type(pid) is not int or pid not in ids or pid in found:
            raise failure
        found[pid] = {"tcgplayerProductId": pid, "status": "unknown_product", "points": []}
    if len(found) != len(ids):
        raise failure
    return [found[pid] for pid in ids]


def get_sample_history() -> list[dict]:
    """Two fixed 30-day public charts. Never reads PULLPRICE_KEY or uses API quota."""
    batch = _request("/examples/history.json", None)
    ids = [517045, 630870]
    rows = _history_rows(batch, ids, 30, None, False)
    for row, finish in zip(rows, ("Holofoil", "Normal"), strict=True):
        if row.get("printing") != finish or len(row["points"]) > 30:
            raise PullPriceError("Unexpected public sample printing or history length.")
        row.update(requestedDays=30, days=30, windowLimited=False)
    return rows


def get_history(products: Iterable[int | str], *, days: int = 30, since: str | None = None,
                observed_only: bool = False, key: str | None = None) -> list[dict]:
    """Return one chart per distinct product ID, oldest point first.

    The API limits Free to 30 days. since is an inclusive UTC date within that
    window. Observations may be asks. Empty points and missing IDs are distinct.
    """
    if type(days) is not int or not 1 <= days <= 90 or type(observed_only) is not bool:
        raise ValueError("Use 1 to 90 whole days and a boolean observed_only.")
    if since is not None and not _day(since):
        raise ValueError("Use a UTC date such as 2026-01-31 for since.")
    ids = _products(products)
    if not ids:
        return []
    token = _token(key)
    requested = days
    size = 2
    with _batch_reader(len(ids) > size) as read:
        if len(ids) > size:
            account = read("/v1/me", token)
            try:
                plan = account["plan"]
                size = plan["historyBatchSize"]
                cap = plan["historyDays"]
                remaining = account["usage"]["remaining"]
            except (KeyError, TypeError):
                raise PullPriceError("Could not verify your plan.") from None
            if (type(size) is not int or size < 1 or type(remaining) is not int
                    or (cap is not None and (type(cap) is not int or cap < 1))):
                raise PullPriceError("Could not verify your plan.")
            if (len(ids) + size - 1) // size > remaining:
                raise PullPriceError("Insufficient requests for this collection.")
            days = min(days, cap or 90)
        params = f"&days={days}"
        if since is not None:
            params += "&since=" + since
        if observed_only:
            params += "&observed_only=true"
        result = []
        for start in range(0, len(ids), size):
            group = ids[start:start + size]
            path = "/v1/history?tcgplayer_ids=" + ",".join(map(str, group)) + params
            batch = read(path, token)
            rows = _history_rows(batch, group, days, since, observed_only)
            for row in rows:
                row.update(requestedDays=requested, days=batch["days"], windowLimited=batch["days"] < requested)
            result.extend(rows)
        return result



def get_quotes(products: Iterable[int | str], *, max_age_days: int = 7,
               market_only: bool = True, key: str | None = None) -> list[dict]:
    """One result per distinct ID, in input order. Price is USD or None.

    Use the price field for calculations. sourcePrice can include excluded asks
    or old observations. A failed batch raises instead of returning a partial list.
    """
    if type(max_age_days) is not int or not 0 <= max_age_days <= 3650 or type(market_only) is not bool:
        raise ValueError("Use a whole age from 0 to 3650 and a boolean market_only.")
    ids = _products(products)
    if not ids:
        return []
    token = _token(key)
    today = datetime.now(timezone.utc).date()
    result = []
    with _batch_reader(len(ids) > 100) as read:
        for start in range(0, len(ids), 100):
            group = ids[start:start + 100]
            path = ("/v1/quotes?tcgplayer_ids=" + ",".join(map(str, group))
                    + f"&max_age_days={max_age_days}&market_only={str(market_only).lower()}")
            batch = read(path, token)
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
    cli.add_argument("--history", type=int, metavar="DAYS", help="Return charts as JSON Lines for 1 to 90 days")
    cli.add_argument("--since", help="Keep dates on or after YYYY-MM-DD within the history window")
    cli.add_argument("--observed-only", action="store_true", help="Exclude carried points from history")
    args = cli.parse_args()
    try:
        if args.history is not None:
            if not args.products or args.find or args.include_asks or args.max_age_days is not None:
                cli.error("Use --history DAYS with product IDs and optional --since or --observed-only.")
            charts = get_history(args.products, days=args.history, since=args.since, observed_only=args.observed_only)
            for chart in charts:
                print(json.dumps(chart, default=str))
            sys.exit(0)
        if args.since is not None or args.observed_only:
            cli.error("Use --history DAYS with --since or --observed-only.")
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
