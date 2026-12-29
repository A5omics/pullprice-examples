"""Price exact finishes by confirmed PullPrice card and TCGplayer product IDs."""
import argparse
import csv
from datetime import datetime, timezone, date
from decimal import Decimal
import io
import json
from pathlib import Path
import re
from urllib.parse import urlencode

import pullprice as api

HEADER = ["card_id", "tcgplayer_id", "printing", "quantity"]
FIELDS = "name,game,set,collectorNumber,tcgplayerProductId,market,prices"
UUID = r"[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}"


def normalized(text):
    return " ".join(text.split()).casefold()


def load(stream):
    reader = csv.reader(stream, strict=True)
    if next(reader, []) != HEADER:
        raise ValueError("Use the exact headers from finishes.csv.")
    rows, products = [], {}
    for values in reader:
        if not values:
            continue
        if len(values) != 4:
            raise ValueError(f"Check column count on line {reader.line_num}.")
        uid, pid, finish, qty = [v.strip() for v in values]
        uid = uid.lower()
        if (not re.fullmatch(UUID, uid) or not re.fullmatch("[1-9][0-9]{0,8}", pid)
                or not finish or not finish.isprintable() or len(finish) > 80
                or not re.fullmatch("[1-9][0-9]{0,6}", qty) or int(qty) > 1000000):
            raise ValueError(f"Check IDs, finish and quantity on line {reader.line_num}.")
        if products.setdefault(uid, pid) != pid:
            raise ValueError("Conflicting product IDs for one card.")
        rows.append((uid, int(pid), finish, int(qty)))
    if not rows or len(products) > 100:
        raise ValueError("Supply 1 to 100 distinct card IDs per file.")
    return rows


def cards_for(rows):
    ids = list(dict.fromkeys(row[0] for row in rows))
    params = urlencode({"ids": ",".join(ids), "fields": FIELDS})
    reply = api._request("/v1/cards?" + params, api._token(None))
    error = api.PullPriceError("Incomplete or unexpected card batch.")
    if not isinstance(reply, dict):
        raise error
    data, missing = reply.get("data"), reply.get("missing")
    if (not isinstance(data, list) or not isinstance(missing, list)
            or type(reply.get("total")) is not int or reply["total"] != len(data)):
        raise error
    cards = {}
    for card in data:
        if (not isinstance(card, dict) or card.get("id") not in ids or card["id"] in cards
                or not isinstance(card.get("market"), dict) or not isinstance(card.get("prices"), list)
                or not isinstance(card.get("name"), str) or not isinstance(card.get("set"), dict)
                or not all(isinstance(p, dict) and isinstance(p.get("printing"), str)
                           for p in card["prices"])):
            raise error
        cards[card["id"]] = card
    for uid in missing:
        if uid not in ids or uid in cards:
            raise error
        cards[uid] = None
    if len(cards) != len(ids):
        raise error
    return cards


def price(card, pid, finish, today):
    if card is None:
        return "missing_card", None, None
    if type(card.get("tcgplayerProductId")) is not int or card["tcgplayerProductId"] != pid:
        return "product_mismatch", None, None
    headline = card["market"]
    if headline.get("currency") != "USD" or headline.get("source") != "tcgcsv_tcgplayer":
        return "unverified_source", None, None
    matches = [p for p in card["prices"] if normalized(p["printing"]) == normalized(finish)]
    if len(matches) != 1:
        return "ambiguous_finish" if matches else "missing_finish", None, None
    row = matches[0]
    value, stamp = row.get("market"), row.get("asOf")
    if (type(value) not in (int, Decimal) or not Decimal(value).is_finite()
            or not 0 < value <= 100000000 or Decimal(value).as_tuple().exponent < -2):
        return "no_market", None, None
    # A single synthetic printing can mirror a listing or an unspecified headline.
    if len(card["prices"]) == 1 and (headline.get("basis") != "market"
            or headline.get("printing") != row["printing"]
            or headline.get("price") != value or headline.get("asOf") != stamp):
        return "unverified_market", None, None
    try:
        observed = date.fromisoformat(stamp)
    except (TypeError, ValueError):
        return "invalid_date", None, None
    if observed.isoformat() != stamp or observed > today:
        return "invalid_date", None, None
    if (today - observed).days > 7:
        return "too_old", stamp, None
    return "quoted", stamp, Decimal(value)


def safe(value):
    if not isinstance(value, str):
        return value
    text = " ".join(value.split())
    return "'" + text if text.startswith(("=", "+", "-", "@")) else text


def report(rows):
    cards = cards_for(rows)
    today = datetime.now(timezone.utc).date()
    buf = io.StringIO(newline="")
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(HEADER + ["name", "game", "set_code", "collector_number", "status",
                              "as_of", "market_usd", "line_usd"])
    subtotal, priced, copies = Decimal(0), 0, 0
    for uid, pid, finish, qty in rows:
        card = cards[uid]
        status, stamp, unit = price(card, pid, finish, today)
        line = None
        copies += qty
        if unit is not None:
            line = unit * qty
            subtotal += line
            priced += qty
        meta = card if card and status != "product_mismatch" else {}
        fields = [uid, pid, finish, qty, meta.get("name"), meta.get("game"),
                  meta.get("set", {}).get("code"), meta.get("collectorNumber"), status, stamp,
                  f"{unit:.2f}" if unit is not None else None, f"{line:.2f}" if line is not None else None]
        writer.writerow(map(safe, fields))
    total = f"USD {subtotal:.2f}" if priced else "unavailable"
    return buf.getvalue(), f"Priced {priced}/{copies} copies. Market subtotal {total}."


def resolve(stream, ask=input, show=print):
    """Save both IDs for each reviewed finish, even when products are shared."""
    try:
        from collector_import import read_list
    except ImportError:
        raise ValueError("Save collector_import.py beside finish_prices.py for --resolve.") from None
    rows = read_list(stream)
    cache = {}
    buf = io.StringIO(newline="")
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(HEADER)
    for key, qty, finish in rows:
        if key not in cache:
            cache[key] = api.find_printings(*key)
        choices = {}
        show(f"{' / '.join(key)} · {qty} × {finish}")
        for card in cache[key]:
            pid = card.get("tcgplayerProductId")
            if not pid or not re.fullmatch(UUID, card["id"]):
                continue
            matches = [p for p in card["prices"] if normalized(p["printing"]) == normalized(finish)]
            if len(matches) != 1:
                continue
            choices[card["id"]] = pid
            show(json.dumps({k: card.get(k) for k in ("id", "name", "tcgplayerProductId", "rarity", "url")}))
        if not choices:
            raise ValueError("No matching linked card with this finish. Check the number and variant.")
        uid = ask("Paste the matching PullPrice card ID or press Enter to cancel: ").strip().lower()
        if uid not in choices:
            raise ValueError("No confirmed match. No file written.")
        writer.writerow([uid, choices[uid], finish, qty])
    data = buf.getvalue()
    load(io.StringIO(data))
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("source", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("-o", "--output", type=Path)
    mode.add_argument("--resolve", type=Path, help="Build an ID file from collector numbers.")
    args = parser.parse_args()
    try:
        target = args.output or args.resolve
        if target and target.exists():
            raise ValueError("Choose a new output filename.")
        with args.source.open(encoding="utf-8-sig", newline="") as src:
            if args.resolve:
                data = resolve(src)
                with args.resolve.open("x", encoding="utf-8", newline="") as out:
                    out.write(data)
                print("Saved reviewed IDs. Price this file with -o to verify the current finishes.")
                return
            rows = load(src)
        if args.check:
            print(f"{len(rows)} rows, {len(set(r[0] for r in rows))} distinct cards. One request before retries.")
            return
        data, summary = report(rows)
        with args.output.open("x", encoding="utf-8", newline="") as out:
            out.write(data)
        print(summary)
    except (ValueError, EOFError, csv.Error, OSError, api.PullPriceError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
