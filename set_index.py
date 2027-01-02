"""Find TCGplayer market coverage by set offline. Python 3.10+, no packages."""
import argparse
import csv
import json
from pathlib import Path
import unicodedata

SNAPSHOT = Path(__file__).with_name("set-index-2027-01-02.csv")
BUCKETS = ("market", "low_ask", "mid_ask", "too_old", "invalid_date",
           "unspecified", "archive_only", "eur_only", "retail_only", "both", "neither")


def normalize(value):
    text = unicodedata.normalize("NFKD", value.casefold())
    return "".join(c for c in text if c.isalnum())


def load(path=SNAPSHOT):
    result = []
    seen = set()
    with path.open(encoding="utf-8-sig", newline="") as src:
        for row in csv.DictReader(src):
            key = row["game"], row["set_code"]
            for k in ("products", *BUCKETS):
                row[k] = int(row[k])
            if (key in seen or not all(key) or row["products"] <= 0
                    or any(row[k] < 0 for k in BUCKETS)
                    or sum(row[k] for k in BUCKETS) != row["products"]
                    or row["market_pct"] != format(100 * row["market"] / row["products"], ".2f")):
                raise ValueError(f"Inconsistent coverage for {key}")
            seen.add(key)
            result.append(row)
    if not result or len({r["measured_utc"] for r in result}) != 1:
        raise ValueError("Expected a single dated snapshot")
    return result


def search(rows, query="", game="", code="", minimum=0, size=1):
    term = normalize(query)
    if query and not term:
        raise ValueError("Include a letter or number in your search")
    return sorted((r for r in rows
                   if (not game or game.casefold() == r["game"].casefold())
                   and (not code or code.casefold() == r["set_code"].casefold())
                   and (term in normalize(r["set_name"]) or query.casefold() in r["set_code"].casefold())
                   and r["products"] >= size
                   and r["market"] * 100 >= minimum * r["products"]),
                  key=lambda r: (-r["market"], r["game"], r["set_code"]))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("query", nargs="?", default="", help="part of a set name or code")
    p.add_argument("--game", default="", help="exact game slug")
    p.add_argument("--code", default="", help="exact set code")
    p.add_argument("--min-market", type=int, default=0, help="minimum percent, 0–100")
    p.add_argument("--min-products", type=int, default=1)
    output = p.add_mutually_exclusive_group()
    output.add_argument("--report-page", type=int, help="return a dated JSON report, ten sets per page")
    output.add_argument("--json", action="store_true", help="return all matches with separate price buckets")
    args = p.parse_args()
    if not 0 <= args.min_market <= 100 or args.min_products < 1:
        p.error("Use a percentage from 0 to 100 and a positive product count")
    try:
        rows = load()
        found = search(rows, args.query, args.game, args.code, args.min_market, args.min_products)
    except (ValueError, OSError, KeyError, TypeError, csv.Error) as e:
        p.error(str(e))
    if args.report_page is not None:
        page = args.report_page
        start = (page - 1) * 10
        if page < 1 or (page > 1 and start >= len(found)):
            p.error("Use page 1 or the nextPage from the previous result")
        print(json.dumps({
            "measuredUtc": rows[0]["measured_utc"],
            "source": "https://github.com/A5omics/pullprice-examples/blob/cd2b43ae2e60e3e97de756457912986c7673b6f7/" + SNAPSHOT.name,
            "rule": "Distinct mapped TCGplayer products with a USD market quote at most seven UTC days old at measurement. Counts only. Asks, archive and references excluded from market.",
            "matches": len(found), "page": page,
            "nextPage": page + 1 if start + 10 < len(found) else None,
            "sets": found[start:start + 10],
        }, ensure_ascii=False))
        return
    if args.json:
        print(json.dumps(found, ensure_ascii=False, indent=2))
        return
    if not found:
        p.error("No matching sets. Try a shorter name or remove a filter.")
    print(f"{rows[0]['measured_utc']} | Showing {min(20,len(found))} of {len(found)} sets by eligible products")
    for r in found[:20]:
        print(f"{r['market_pct']:>6}%  {r['market']:>5}/{r['products']:<5}  "
              f"{r['game']} / {r['set_code']}  {r['set_name']}")
    print("USD market only. Use --json for all matches, asks and separate reference counts.")


if __name__ == "__main__":
    main()
