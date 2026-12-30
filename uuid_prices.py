"""Check up to 100 distinct PullPrice UUIDs in one cards request. Python 3.10+."""
import argparse
from datetime import date, datetime, timezone
from decimal import Decimal
import json
import sys

import pullprice as api
from uuid_history import _items


def _today():
    return datetime.now(timezone.utc).date()


def _selection(cards):
    selected = _items(cards)
    if not 1 <= len(selected) <= 100:
        raise ValueError("Choose 1 to 100 distinct card UUIDs.")
    expected = {}
    for card in cards:
        if isinstance(card, dict):
            uid, product = card["cardId"].lower(), card.get("productId")
            if product is not None and (type(product) is not int or not 1 <= product <= 999999999):
                raise ValueError("Invalid product ID.")
            if uid in expected and expected[uid] != product:
                raise ValueError("Conflicting product IDs.")
            expected[uid] = product
    return selected, expected


def _index(body, selected):
    if not isinstance(body, dict) or not isinstance(body.get("data"), list) or not isinstance(body.get("missing"), list):
        raise api.PullPriceError("Invalid cards response.")
    data = body["data"]
    if type(body.get("total")) is not int or body["total"] != len(data):
        raise api.PullPriceError("Invalid card count.")
    rows = {}
    for row in data:
        if not isinstance(row, dict) or not isinstance(row.get("market"), dict):
            raise api.PullPriceError("Invalid card.")
        uid = row.get("id")
        if not isinstance(uid, str) or uid not in selected or uid in rows:
            raise api.PullPriceError("Unexpected or repeated card.")
        rows[uid] = row
    for uid in body["missing"]:
        if not isinstance(uid, str) or uid not in selected or uid in rows:
            raise api.PullPriceError("Unexpected or repeated missing ID.")
        rows[uid] = None
    if rows.keys() != selected.keys():
        raise api.PullPriceError("Incomplete response.")
    return rows


def _status(row, game, finish, product, today, age):
    if row is None:
        return "missing"
    market = row["market"]
    if game and game != row.get("game"):
        return "game_mismatch"
    if product is not None and (type(row.get("tcgplayerProductId")) is not int or product != row["tcgplayerProductId"]):
        return "product_mismatch"
    if market.get("price") is None:
        return "unpriced"
    printing = market.get("printing")
    if not isinstance(printing, str) or not printing.strip() or (finish and printing != finish):
        return "printing_mismatch"
    if market.get("source") != "tcgcsv_tcgplayer" or market.get("currency") != "USD":
        return "other_source_or_currency"
    if market.get("basis") != "market":
        return "not_market"
    try:
        observed = date.fromisoformat(market["asOf"])
    except (KeyError, TypeError, ValueError):
        return "invalid_date"
    if observed.isoformat() != market["asOf"] or observed > today:
        return "invalid_date"
    if (today - observed).days > age:
        return "too_old"
    amount = market["price"]
    if type(amount) not in (int, Decimal):
        return "invalid_price"
    value = Decimal(amount)
    if not value.is_finite() or not Decimal("0.01") <= value < 50000 or value != value.quantize(Decimal("0.01")):
        return "invalid_price"
    return "quoted"


def prices(cards, *, max_age_days=7, key=None):
    """Return one row per distinct UUID in input order. USD amounts are Decimal or None."""
    if type(max_age_days) is not int or not 0 <= max_age_days <= 7:
        raise ValueError("Choose 0 through 7 UTC days.")
    selected, expected = _selection(cards)
    path = "/v1/cards?ids=" + ",".join(selected) + "&fields=game,name,tcgplayerProductId,market"
    rows = _index(api._request(path, api._token(key)), selected)
    today = _today()
    result = []
    for uid, (game, finish) in selected.items():
        row = rows[uid]
        status = _status(row, game, finish, expected.get(uid), today, max_age_days)
        card = row or {}
        market = card.get("market", {})
        result.append(dict(cardId=uid, name=card.get("name"), game=card.get("game"),
                           productId=card.get("tcgplayerProductId"), printing=market.get("printing"),
                           status=status, asOf=market.get("asOf"),
                           priceUSD=Decimal(market["price"]) if status == "quoted" else None))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--ids", nargs="+")
    inputs.add_argument("--inventory")
    parser.add_argument("--max-age-days", type=int, default=7)
    args = parser.parse_args()
    try:
        cards = args.ids
        if args.inventory:
            with open(args.inventory, encoding="utf-8") as source:
                cards = json.load(source)
            if not isinstance(cards, list) or not all(isinstance(c, dict) for c in cards):
                raise ValueError()
        print(json.dumps(prices(cards, max_age_days=args.max_age_days), default=str, indent=2))
    except (OSError, ValueError, api.PullPriceError):
        print("Check the UUIDs, inventory, date limit, API response and PULLPRICE_KEY.", file=sys.stderr)
        sys.exit(1)
