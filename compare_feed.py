"""Compare public PullPrice checklist quotes with TCGCSV for 11 frozen printings."""
from datetime import datetime, timezone
from decimal import Decimal
from email.utils import parsedate_to_datetime
from http.client import HTTPSConnection
import argparse
import json
from pathlib import Path

from public_prices import lookup
from pullprice import _request, _token, _history_rows

GROUPS = {
    "wtr-2726": ("fab-welcome-to-rathe", 62, 2726),
    "mew-23237": ("pokemon-151", 3, 23237),
    "fdn-23556": ("mtg-foundations", 1, 23556),
}


def fetch_feed(category, group):
    path = f"/tcgplayer/{category}/{group}/prices"
    conn = HTTPSConnection("tcgcsv.com", timeout=20)
    try:
        conn.request("GET", path, headers={
            "User-Agent": "PullPrice-Examples/1.0 (+https://github.com/A5omics/pullprice-examples)",
            "Accept": "application/json",
        })
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError(f"TCGCSV returned {response.status} for {path}")
        modified = response.getheader("Last-Modified")
        day = parsedate_to_datetime(modified).astimezone(timezone.utc).date() if modified else None
        body = json.loads(response.read(4_000_001), parse_float=Decimal)
        if not body.get("success") or not body.get("results"):
            raise ValueError(f"Invalid price response for {path}")
        return day, body["results"]
    finally:
        conn.close()


def compare(card, checklist, feed, modified, today):
    pid, finish = card["tcgplayerProductId"], card["printing"]
    matches = [r for r in checklist if r["tcgplayerProductId"] == pid]
    sources = [r for r in feed if r["productId"] == pid and r["subTypeName"] == finish]
    result = dict(product=pid, printing=finish, feedFileDay=str(modified) if modified else None,
                  asOf=None, priceCheck="excluded", sameDateCheck="excluded")
    if len(matches) != 1 or len(sources) != 1:
        return dict(result, reason="missing_or_ambiguous")
    row = matches[0]
    result["asOf"] = row["asOf"]
    if row["printing"] != finish:
        return dict(result, reason="different_finish")
    if row["status"] != "quoted" or row["basis"] != "market" or row["asOf"] != str(today):
        return dict(result, reason="no_current_market_quote")
    value = sources[0]["marketPrice"]
    if type(value) not in (Decimal, int) or not Decimal(value).is_finite() or value <= 0:
        return dict(result, reason="no_feed_market")
    if modified is None or not 0 <= (today - modified).days <= 1:
        return dict(result, reason="missing_or_old_feed_date")
    result["priceCheck"] = "match" if value * 100 == row["marketUsdCents"] else "different"
    if modified == today:
        result["sameDateCheck"] = result["priceCheck"]
    else:
        result["reason"] = "different_file_date"
    return result


def load_history(ids):
    token = _token(None)
    rows = []
    for i in range(0, len(ids), 2):
        pair = ids[i:i + 2]
        path = "/v1/history?tcgplayer_ids=" + ",".join(map(str, pair)) + "&days=3&observed_only=true"
        response = _request(path, token)
        _history_rows(response, pair, 3, None, True)
        rows.extend(response["data"])
    return rows


def compare_low(card, history, feed, modified, today):
    """History min is a low ask. The history avg field can mix bases."""
    if not modified or not 0 <= (today - modified).days <= 1:
        return "no_recent_file_date"
    pid, finish = card["tcgplayerProductId"], card["printing"]
    matches = [r for r in history if r["tcgplayerProductId"] == pid and r["printing"] == finish]
    quotes = [r for r in feed if r["productId"] == pid and r["subTypeName"] == finish]
    if len(matches) != 1 or len(quotes) != 1:
        return "missing_or_ambiguous"
    points = [p for p in matches[0]["history"] if p["date"] == str(modified) and p["observed"] is True]
    if len(points) != 1:
        return "no_unique_observation"
    values = (points[0].get("min"), quotes[0].get("lowPrice"))
    if any(type(x) not in (Decimal, int) or not Decimal(x).is_finite() or x <= 0 for x in values):
        return "missing_low"
    return "match" if values[0] == values[1] else "different"


def run(history_reader=None):
    sample = json.loads(Path(__file__).with_name("identity-2027-01-01.json").read_text())
    today = datetime.now(timezone.utc).date()
    rows = []
    for code, (edition, category, group) in GROUPS.items():
        cards = [c for c in sample if c["setCode"] == code]
        ids = [c["tcgplayerProductId"] for c in cards]
        prices = lookup(edition, products=ids, today=today)
        modified, feed = fetch_feed(category, group)
        history = history_reader(ids) if history_reader else []
        for card in cards:
            row = dict(setCode=code, **compare(card, prices["products"], feed, modified, today))
            if history_reader:
                row["sameDateLowCheck"] = compare_low(card, history, feed, modified, today)
            rows.append(row)
    if datetime.now(timezone.utc).date() != today or len({r["product"] for r in rows}) != 11:
        raise ValueError("Sample changed or run crossed UTC midnight. Check inputs and rerun.")
    return dict(retrievedUTC=str(today), rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history", action="store_true", help="Compare same-day lows using PULLPRICE_KEY")
    args = parser.parse_args()
    print(json.dumps(run(load_history if args.history else None), indent=2))
