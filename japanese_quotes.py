"""Check one to 100 confirmed Japanese Pokémon singles with one PullPrice quote batch."""
import argparse
from datetime import date, datetime, timezone
from decimal import Decimal
import json
import re

from japanese_singles import lookup_product
from pullprice import get_quotes, PullPriceError


def require(ok):
    if not ok:
        raise PullPriceError("Identity or price evidence changed. Check the product and set in the finder.")


def cents(value):
    require(type(value) in (Decimal, int) and Decimal(value).is_finite() and 0 < value < 10**9)
    amount = Decimal(value) * 100
    require(amount == int(amount))
    return int(amount)


def observation(raw, today, *, recent=False):
    day, printing = raw.get("asOf"), raw.get("printing")
    require(isinstance(day, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", day))
    require(isinstance(printing, str) and printing.strip() and printing.isprintable())
    try:
        age = (today - date.fromisoformat(day)).days
    except ValueError:
        raise PullPriceError("Invalid observation date.") from None
    require(age >= 0 and (not recent or age <= 7))
    return {"usdCents": cents(raw.get("price")), "asOf": day, "printing": printing,
            "basis": raw["basis"], "source": raw["source"]}


def report(products):
    if not 1 <= len(products) <= 100 or len(set(products)) != len(products):
        raise ValueError("Choose one to 100 distinct product IDs.")
    cards = [lookup_product(pid)["match"] for pid in products]
    if not all(cards):
        raise ValueError("Product outside the Japanese singles directory. Try https://api.pull-price.com/find")
    today = datetime.now(timezone.utc).date()
    quotes = get_quotes(products, market_only=True, max_age_days=7)
    require(datetime.now(timezone.utc).date() == today)
    results = []
    for card, row in zip(cards, quotes, strict=True):
        pid = card["tcgplayerProductId"]
        status = row["status"]
        require(row["tcgplayerProductId"] == pid)
        if status != "unknown_product":
            require(row.get("game") == "pokemon-japan" and row.get("setCode") == card["set"]
                    and row.get("name") == card["name"])
        current = ask = archive = None
        ref = row.get("referenceQuote")
        if status == "reference_only":
            require(isinstance(ref, dict) and type(ref.get("productId")) is int and ref["productId"] == pid
                    and ref.get("source") == "tcgcsv_archive" and ref.get("currency") == "USD"
                    and ref.get("basis") in ("market", "low_ask") and row.get("sourcePrice") is None)
            archive = observation(ref, today)
        else:
            require(ref is None)
        if status == "quoted":
            require(row.get("basis") == "market")
            current = observation(dict(row, source="tcgcsv_tcgplayer"), today, recent=True)
        elif status == "not_market":
            require(row.get("basis") in ("low_ask", "mid_ask"))
            ask = observation(dict(row, price=row.get("sourcePrice"), source="tcgcsv_tcgplayer"),
                              today, recent=True)
        results.append(dict(card, status=status, currentMarket=current, currentAsk=ask, archive=archive))
    return {"checkedUTC": today.isoformat(), "currency": "USD", "cards": results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("products", nargs="+", metavar="PRODUCT_ID")
    try:
        print(json.dumps(report(parser.parse_args().products), ensure_ascii=False, indent=2))
    except (ValueError, PullPriceError) as exc:
        parser.error(str(exc))
