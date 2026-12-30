"""Compare Flesh and Blood Normal and Marvel Cold Foil products. Python 3.10+."""
import argparse
from decimal import Decimal
import json
from pathlib import Path
import re
from uuid import UUID

DATE = "2026-12-30"
ROOT = Path(__file__).resolve().parent
GAME = "flesh-blood-tcg"
API = "https://api.pull-price.com"


def directory():
    pairs = json.loads((ROOT / f"fab-marvel-{DATE}.json").read_text(encoding="utf8"))
    index, seen, urls = {}, set(), set()
    for a, b in pairs:
        number, code = a["collector_number"], a["set_code"]
        if (not re.fullmatch("[A-Z]{3}[0-9]{3}", number) or number in index
                or not re.fullmatch("[a-z0-9_-]+", code) or not a["name"].strip()
                or b["name"] != a["name"] + " (Marvel)"):
            raise ValueError("Ambiguous pair in the snapshot.")
        for card, finish in zip((a, b), ("Normal", "Cold Foil")):
            pid, uid, slug = card["tcgplayer_product_id"], card["card_id"], card["slug"]
            if (card["collector_number"] != number or card["set_code"] != code
                    or card["price_printing"] != finish or type(pid) is not int
                    or not 0 < pid < 10**9 or pid in index or uid in seen or str(UUID(uid)) != uid
                    or not re.fullmatch("[a-z0-9_-]+", slug) or (code, slug) in urls):
                raise ValueError("Inconsistent product in the snapshot.")
            seen.add(uid)
            urls.add((code, slug))
            card["url"] = f"https://pull-price.com/cards/{GAME}/{code}/{slug}"
            index[pid] = (a, b)
        index[number] = (a, b)
    return index


def resolve(index, term):
    term = term.strip().upper()
    key = int(term) if re.fullmatch("[1-9][0-9]{0,8}", term) else term
    if key not in index:
        raise ValueError("No verified pair in this snapshot. Check the number or use the PullPrice finder.")
    return index[key]


def align(pair, series):
    values = []
    if len(series) != 2:
        raise ValueError("Incomplete response.")
    for card, row in zip(pair, series):
        if (row.get("tcgplayerProductId") != card["tcgplayer_product_id"]
                or row.get("cardId") != card["card_id"] or row.get("name") != card["name"]
                or row.get("game") != GAME or row.get("printing") != card["price_printing"]
                or row.get("days") != 30):
            raise ValueError("Missing or changed product. Verify both printings.")
        values.append({p["date"]: p["usd"] for p in row["points"]
                       if p["observed"] and p["usd"] is not None})
    normal, foil = values
    rows = []
    for day in sorted(normal.keys() | foil.keys()):
        left, right = normal.get(day), foil.get(day)
        rows.append(dict(date=day, normalUSD=left, marvelUSD=right,
                         differenceUSD=right-left if left is not None and right is not None else None))
    return dict(days=30, basis="Observed daily averages in USD, including possible listings",
                sharedDates=len(normal.keys() & foil.keys()), rows=rows)


def report(pair, mode=None):
    a, b = ids = [card["tcgplayer_product_id"] for card in pair]
    out = dict(directoryUTC=DATE, cards=pair,
               preview=f"{API}/try?via=github&product={a}&compare={b}",
               historyCommand=f"python3 fab_marvel.py {a} --history",
               nodeCommand=f"node mcp/history-report.mjs {a} {b}")
    if mode is None:
        return out
    import pullprice
    if mode == "sample":
        if ids != [551458, 543928]:
            raise ValueError("The offline history sample covers MST001 only.")
        batch = json.loads((ROOT / f"nuu-history-{DATE}.json").read_text(), parse_float=Decimal)
        series = pullprice._history_rows(batch, ids, 30, None, True)
        for row in series:
            row["days"] = batch["days"]
        out["sampleUTC"] = DATE
    elif mode == "history":
        series = pullprice.get_history(ids, days=30, observed_only=True)
    else:
        raise ValueError("Choose sample or history.")
    out["history"] = align(pair, series)
    return out


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("product", help="Printed number such as MST001 or either TCGplayer ID")
    group = cli.add_mutually_exclusive_group()
    group.add_argument("--sample", dest="mode", action="store_const", const="sample",
                       help="Read the dated MST001 history offline")
    group.add_argument("--history", dest="mode", action="store_const", const="history",
                       help="Request both histories using PULLPRICE_KEY")
    args = cli.parse_args()
    import sys
    if sys.version_info < (3, 10):
        cli.exit(1, "Run with Python 3.10 or newer.\n")
    try:
        result = report(resolve(directory(), args.product), args.mode)
        print(json.dumps(result, default=str, ensure_ascii=False, indent=2))
    except (OSError, ImportError, KeyError, TypeError, RuntimeError, ValueError) as error:
        cli.exit(1, (str(error) if type(error) is ValueError else
                     "Cannot verify the result. Check the snapshot files and API access.") + "\n")
