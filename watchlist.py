"""Reprice a local TCGplayer product CSV with Python 3.10+ and PULLPRICE_KEY."""
import argparse
from collections import Counter
import csv
from datetime import date, datetime, timezone
from decimal import Decimal
from http.client import HTTPSConnection, HTTPException
import io
import gzip
import json
import zlib
import os
import re
import sys
import time

HISTORY = ("tcgplayer_id quantity name printing price_usd basis as_of line_usd "
           "first_day last_day change_usd_per_card reference_usd reference_date reference_basis status").split()
INVENTORY = ("tcgplayer_id quantity name requested_printing printing status price_usd line_usd "
             "basis as_of game set_code collector_number reference_usd reference_date reference_basis "
             "reference_printing trend_eur trend_date retail_usd_by_source_and_finish retail_date").split()
ALIASES = {"tcgplayerid": "id", "tcgplayerproductid": "id", "quantity": "qty", "qty": "qty",
           "finish": "printing", "printing": "printing"}
AGE = 7


class ImportFailure(Exception):
    """Stop before emitting an incomplete CSV."""


def require(ok):
    if not ok:
        raise ImportFailure("Unexpected or incomplete PullPrice response. No CSV generated.")


def today():
    return datetime.now(timezone.utc).date()


def get(path):
    key = os.getenv("PULLPRICE_KEY", "").strip()
    if not key or not key.isascii() or not key.isprintable() or " " in key:
        raise ImportFailure("Set PULLPRICE_KEY in your environment or use --check offline.")
    for attempt in range(3):
        conn = HTTPSConnection("api.pull-price.com", timeout=30)
        try:
            conn.request("GET", "/v1/" + path, headers={
                "Authorization": "Bearer " + key, "Accept": "application/json", "Accept-Encoding": "gzip",
                "User-Agent": "PullPrice-Watchlist/1.3 (+https://api.pull-price.com/watchlist)"})
            response = conn.getresponse()
            code = response.status
            if code == 200:
                encoding = (response.getheader("Content-Encoding") or "identity").strip().lower()
                if encoding == "gzip":
                    with gzip.GzipFile(fileobj=response, mode="rb") as body:
                        return json.load(body, parse_float=Decimal)
                if encoding != "identity":
                    raise ValueError("Unsupported response encoding")
                return json.load(response, parse_float=Decimal)
            delay = response.getheader("Retry-After")
            burst = code == 429 and delay is not None and response.getheader("X-Quota-Remaining") != "0"
            if attempt == 2 or not (burst or code in (502, 503, 504)):
                raise ImportFailure(f"PullPrice HTTP {code}. Check your key and plan limits.")
            if delay is not None and (not re.fullmatch("[0-9]{1,3}", delay) or int(delay) > 65):
                raise ImportFailure(f"PullPrice HTTP {code}. Retry later.")
            wait = max(int(delay or 0), 2 ** attempt)
        except (OSError, HTTPException, ValueError, EOFError, zlib.error):
            raise ImportFailure("Failed to read PullPrice JSON over HTTPS.") from None
        finally:
            conn.close()
        time.sleep(wait)


def load_csv(src):
    reader = csv.reader(src, strict=True)
    fields = [ALIASES.get(re.sub(r"[\s_-]", "", h).casefold()) for h in next(reader, [])]
    if "id" not in fields or any(f is None for f in fields) or len(set(fields)) != len(fields):
        raise ImportFailure("Use one tcgplayer_id column and optional quantity and printing columns. "
                            "Remove extra or duplicate headers. Use product IDs, never SKU IDs.")
    counts = {}
    for row in reader:
        if not row:
            continue
        values = dict(zip(fields, (v.strip() for v in row)))
        if len(row) != len(fields):
            raise ImportFailure(f"Wrong number of columns on line {reader.line_num}.")
        pid, qty = values["id"], values.get("qty", "1")
        if not re.fullmatch("[0-9]{1,9}", pid) or not int(pid):
            raise ImportFailure(f"Invalid product ID on line {reader.line_num}.")
        if not re.fullmatch("[0-9]{1,7}", qty) or not 1 <= int(qty) <= 1_000_000:
            raise ImportFailure(f"Quantity must be 1 to 1000000 on line {reader.line_num}.")
        printing = " ".join(values.get("printing", "").split())
        if len(printing) > 80 or not printing.isprintable():
            raise ImportFailure(f"Invalid printing on line {reader.line_num}.")
        key = (int(pid), printing.casefold())
        counts[key] = (counts.get(key, (0, ""))[0] + int(qty), printing)
    if not counts:
        raise ImportFailure("No cards. Use the sample CSV headers.")
    return counts


def amount(v):
    if v is None:
        return None
    require(type(v) in (int, Decimal))
    value = Decimal(v)
    require(value.is_finite() and 0 < value < 10**12 and value == value.quantize(Decimal("0.01")))
    return value


def stamp(v):
    require(isinstance(v, str) and re.fullmatch(r"\d{4}-\d\d-\d\d", v))
    return date.fromisoformat(v)


def check_batch(batch, ids, inventory, days, now):
    require(batch["currency"] == "USD" and batch["source"] == "tcgcsv_tcgplayer")
    data, missing = batch["data"], batch["missing"]
    require(isinstance(data, list) and isinstance(missing, list))
    keys = [r["tcgplayerProductId"] for r in data] + missing
    require(all(type(k) is int for k in keys) and sorted(keys) == sorted(ids))
    if inventory:
        require(batch["marketOnly"] is True and batch["maxAgeDays"] == AGE)
        require(batch["total"] == len(data) and batch["quoted"] == sum(r["status"] == "quoted" for r in data))
    else:
        require(batch["days"] == days and batch["lane"] == "raw")
    for r in data:
        require(isinstance(r["name"], str) and r["name"])
        if not inventory:
            require(r["market"]["currency"] == "USD" and isinstance(r["history"], list))
            continue
        if r["status"] == "quoted":
            require(r["basis"] == "market" and 0 <= (now - stamp(r["asOf"])).days <= AGE)
            require(amount(r["price"]) is not None and amount(r["sourcePrice"]) == r["price"])
        else:
            require(r["price"] is None and r["status"] in (
                "reference_only", "regional_only", "no_quote", "too_old", "not_market", "unspecified", "invalid_date"))
    return data


def fetch_cards(ids, inventory, days):
    now = today()
    size = 100
    if not inventory or len(ids) > size:
        info = get("me")
        if not inventory:
            plan = info["plan"]
            days = min(days, plan["historyDays"] or 90)
            size = plan["historyBatchSize"]
            require(type(size) is int and size > 0 and 1 <= days <= 90)
        needed = (len(ids) + size - 1) // size
        if needed > info["usage"]["remaining"]:
            raise ImportFailure(f"Budget {needed} more requests before retries. Check your monthly allowance.")
        if not inventory:
            print(f"History · {days} days · {needed} batches plus plan check", file=sys.stderr)
    cards = {}
    for i in range(0, len(ids), size):
        group = ids[i:i + size]
        numbers = ",".join(map(str, group))
        path = ("quotes?tcgplayer_ids=" + numbers + "&market_only=true&max_age_days=" + str(AGE)
                if inventory else "history?tcgplayer_ids=" + numbers + "&days=" + str(days))
        for card in check_batch(get(path), group, inventory, days, now):
            cards[card["tcgplayerProductId"]] = card
    if now != today():
        raise ImportFailure("UTC date changed during refresh. Run the import again.")
    return cards, now


def inventory_values(card, row):
    trend = card.get("regionalQuote") or {}
    retail = card.get("retailReference") or {}
    require(not trend or (trend["currency"] == "EUR" and trend["source"] == "cardmarket"
                          and trend["basis"] == "trend"))
    require(not retail or (retail["currency"] == "USD" and retail["basis"] == "retail"))
    prices = [f'{p["source"]} {p["finish"]} {amount(p["price"])}' for p in retail.get("prices", [])]
    row.update(game=card["game"], set_code=card["setCode"], collector_number=card["collectorNumber"],
               trend_eur=amount(trend.get("price")), trend_date=trend.get("asOf"),
               retail_usd_by_source_and_finish=" | ".join(prices), retail_date=retail.get("asOf"))
    if row["status"] != "printing_mismatch":
        row["status"] = card["status"]
        if prices and row["status"] == "no_quote":
            row["status"] = "retail_only"
        if row["status"] == "quoted":
            row["price_usd"] = amount(card["price"])


def history_values(card, row, now):
    points, market = card["history"], card["market"]
    price = amount(market["price"])
    if price is not None:
        age = (now - stamp(market["asOf"])).days
        require(age >= 0)
        row["price_usd"] = price
        row["status"] = ("older_quote" if age > 2 else "no_recent_history" if not points else
                         "quoted" if market["basis"] == "market" else "not_market")
    elif card.get("referenceQuote"):
        row["status"] = "reference_only"
    elif card.get("regionalQuote"):
        row["status"] = "regional_only"
    elif card.get("retailReference"):
        row["status"] = "retail_only"
    else:
        row["status"] = "no_quote"
    if points and market["printing"] == card["printing"]:
        dates = [stamp(p["date"]) for p in points]
        require(dates[0] <= now and dates == sorted(set(dates), reverse=True))
        require(all(type(p.get("observed")) is bool for p in points))
        recorded = [(d, amount(p["avg"])) for d, p in zip(dates, points)
                    if p["observed"] and p["avg"] is not None]
        if recorded:
            row.update(first_day=recorded[-1][0], last_day=recorded[0][0])
        if len(recorded) >= 2:
            row["change_usd_per_card"] = recorded[0][1] - recorded[-1][1]


def make_row(pid, quantity, wanted, card, inventory, now):
    row = dict(tcgplayer_id=pid, quantity=quantity, requested_printing=wanted, status="unknown_product")
    if not card:
        return row
    market = card if inventory else card["market"]
    printing = market["printing"]
    ref = card.get("referenceQuote") or {}
    row.update(name=card["name"], printing=printing, basis=market["basis"], as_of=market["asOf"],
               reference_usd=amount(ref.get("price")), reference_date=ref.get("asOf"),
               reference_basis=ref.get("basis"), reference_printing=ref.get("printing"))
    if wanted and wanted.casefold() != " ".join((printing or "").split()).casefold():
        row["status"] = "printing_mismatch"
    if inventory:
        inventory_values(card, row)
    elif row["status"] != "printing_mismatch":
        history_values(card, row, now)
    if row.get("price_usd") is not None:
        row["line_usd"] = row["price_usd"] * quantity
    return row


def safe(value):
    if not isinstance(value, str):
        return value
    text = value.replace("\r", " ").replace("\n", " ").replace("\t", " ")
    return "'" + text if text.lstrip().startswith(("=", "+", "-", "@")) else text


def report(counts, inventory, days):
    ids = list(dict.fromkeys(pid for pid, _ in counts))
    cards, now = fetch_cards(ids, inventory, days)
    buffer = io.StringIO(newline="")
    columns = INVENTORY if inventory else HISTORY
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(columns)
    subtotal = Decimal(0)
    copies = Counter()
    for (pid, _), (quantity, printing) in counts.items():
        row = make_row(pid, quantity, printing, cards.get(pid), inventory, now)
        writer.writerow([safe(row.get(k)) for k in columns])
        copies[row["status"]] += quantity
        subtotal += row.get("line_usd", 0)
    summary = " · ".join(f"{k} {v}" for k, v in sorted(copies.items()))
    if inventory:
        value = f"USD {subtotal:.2f}" if copies["quoted"] else "unavailable"
        summary = f"Market subtotal {value} · {copies['quoted']}/{sum(copies.values())} copies · " + summary
    return buffer.getvalue(), summary


def history_estimate(products, days):
    # One /me request per run, followed by batches of unique product IDs.
    for tier, size, limit in [("Free", 2, 30), ("Hobby", 10, 90), ("Starter", 25, 90),
                              ("Pro", 50, 90), ("Business", 50, 90)]:
        calls = 1 + (products + size - 1) // size
        cap = " (plan cap)" if days > limit else ""
        yield f"{tier} · {min(days, limit)} days{cap} · {calls} calls per run · {30 * calls} for 30 runs"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", help="CSV with tcgplayer_id and optional quantity and printing")
    parser.add_argument("--check", action="store_true", help="check CSV locally without a key or network")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--days", type=int, choices=range(1, 91), metavar="1-90", help="history window, default 90 before plan limits")
    mode.add_argument("--inventory", action="store_true", help="market USD only, at most 7 UTC days old")
    parser.add_argument("-o", "--output", help="write a new CSV after all batches pass, never overwrite")
    args = parser.parse_args()
    if args.check and args.output:
        parser.error("--check does not write a file")
    try:
        with open(args.file, encoding="utf-8-sig", newline="") as src:
            counts = load_csv(src)
        products = len({pid for pid, _ in counts})
        if args.check:
            calls = (products + 99) // 100 + int(products > 100)
            copies = sum(q for q, _ in counts.values())
            print(f"{products} products · {copies} copies · {len(counts)} lines · "
                  f"{calls} inventory request(s) before retries. No requests sent.")
            if args.days is not None:
                print("History estimates include one plan check per run, before retries.")
                for line in history_estimate(products, args.days):
                    print(line)
                if products <= 1_000_000:
                    print("Compare plans for 30 runs (opens with counts only)")
                    print(f"https://api.pull-price.com/pricing/estimate?products={products}&days={args.days}&refreshes=30#result")
            return
        if args.output and os.path.lexists(args.output):
            raise ImportFailure("Output already exists. Choose a new filename.")
        content, summary = report(counts, args.inventory, args.days or 90)
        if args.output:
            with open(args.output, "x", encoding="utf-8", newline="") as dest:
                dest.write(content)
        else:
            sys.stdout.write(content)
        print(summary, file=sys.stderr)
    except ImportFailure as error:
        sys.exit(str(error))
    except (OSError, csv.Error, UnicodeError):
        sys.exit("Could not read or write the CSV. Check UTF-8 encoding, commas, paths and permissions.")
    except (KeyError, TypeError, ValueError, ArithmeticError, AttributeError):
        sys.exit("Invalid PullPrice response. Check your plan and retry.")


if __name__ == "__main__":
    main()
