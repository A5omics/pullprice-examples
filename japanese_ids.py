"""Match Japanese Pokémon products across marketplaces without blending prices."""
import argparse
from datetime import datetime, timezone
from decimal import Decimal
import json
from pathlib import Path

from pullprice import get_quotes, PullPriceError

DIRECTORY = Path(__file__).with_name("japanese-ids-2026-12-30.json")


def directory():
    cards = json.loads(DIRECTORY.read_text(encoding="utf-8"))
    for field in ("tcgplayerProductId", "cardmarketProductId", "cardId"):
        if len({card[field] for card in cards}) != len(cards):
            raise ValueError("Duplicate directory ID.")
    return cards


def trends(path, wanted):
    raw = json.loads(Path(path).read_text(encoding="utf-8"), parse_float=Decimal)
    if not isinstance(raw, dict) or raw.get("version") != 1 or not isinstance(raw.get("priceGuides"), list):
        raise ValueError("Expected a Cardmarket version 1 price guide.")
    stamp = raw.get("createdAt")
    when = datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%S%z") if isinstance(stamp, str) else None
    if not when or not when.tzinfo or when > datetime.now(timezone.utc):
        raise ValueError("Expected a dated guide with a time zone.")
    result = {}
    for row in raw["priceGuides"]:
        if not isinstance(row, dict) or type(row.get("idProduct")) is not int:
            raise ValueError("Invalid guide product.")
        pid = row["idProduct"]
        if pid not in wanted:
            continue
        if pid in result or row.get("idCategory") != 51 or row.get("currency", "EUR") != "EUR":
            raise ValueError("Duplicate product, incompatible category or currency.")
        result[pid] = None
        if any(v for k, v in row.items() if "-" in k):
            continue
        amounts = [row.get("trend"), row.get("avg30")]
        if all(type(v) in (int, Decimal) and Decimal(v).is_finite() and 0 < v < 10**9 for v in amounts):
            result[pid] = {"eur": str(row["trend"]), "guideCreatedAt": stamp}
    return result


def report(ids, *, reverse=False, guide=None, live=False):
    if not 1 <= len(ids) <= 100 or len(ids) != len(set(ids)):
        raise ValueError("Choose 1 to 100 distinct IDs from one marketplace.")
    field = "cardmarketProductId" if reverse else "tcgplayerProductId"
    index = {row[field]: row for row in directory()}
    if any(type(pid) is not int or pid not in index for pid in ids):
        raise ValueError("ID outside this sample. Check the marketplace and see https://api.pull-price.com/find")
    cards = [index[pid] for pid in ids]
    if guide:
        values = trends(guide, {r["cardmarketProductId"] for r in cards})
        for card in cards:
            card["cardmarketProductTrend"] = values.get(card["cardmarketProductId"])
    if live:
        quotes = get_quotes([c["tcgplayerProductId"] for c in cards], market_only=True, max_age_days=7)
        for card, row in zip(cards, quotes, strict=True):
            expected = dict(tcgplayerProductId=card["tcgplayerProductId"], id=card["cardId"],
                            game="pokemon-japan", setCode=card["setCode"], name=card["name"],
                            collectorNumber=card["number"])
            if any(row.get(k) != v for k, v in expected.items()):
                raise PullPriceError("Product identity changed. Recheck the set, number and product ID.")
            card["pullpriceStatus"] = row["status"]
            card["tcgplayerMarket"] = None
            if row["status"] == "quoted":
                card["tcgplayerMarket"] = {"usd": str(row["price"]), "asOf": row["asOf"],
                                           "printing": row["printing"]}
    return cards


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("ids", nargs="+", type=int, help="TCGplayer product IDs by default")
    cli.add_argument("--cardmarket", action="store_true", help="Input Cardmarket product IDs")
    cli.add_argument("--guide", type=Path, help="Local Cardmarket price_guide_6.json")
    cli.add_argument("--live", action="store_true", help="Check market USD via PULLPRICE_KEY")
    args = cli.parse_args()
    try:
        print(json.dumps(report(args.ids, reverse=args.cardmarket, guide=args.guide, live=args.live),
                         ensure_ascii=False, indent=2))
    except (ValueError, OSError, PullPriceError) as exc:
        cli.error(str(exc))
