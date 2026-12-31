"""Preview up to ten TCGplayer products from a local CSV with seven public PullPrice checklists."""
import argparse
import csv
import json
import sys
from http.client import HTTPException

from public_prices import download
from quickstart import directory, quotes
from watchlist import ImportFailure, load_csv


def preview(src, *, read=download, today=None):
    """Fetch only public set files. Never send the CSV, a quantity, an ID or a key."""
    counts = load_csv(src)
    ids = list(dict.fromkeys(pid for pid, _ in counts))
    if len(ids) > 10:
        raise ImportFailure("Choose up to ten distinct product IDs for this preview. "
                            "Use watchlist.py --check for larger files.")
    catalog = {row[1]: row for row in directory()}
    sample = quotes([catalog[pid] for pid in ids if pid in catalog], read, today)
    hits = {row["tcgplayerProductId"]: row for row in sample["products"]}
    rows = []
    subtotal = priced = copies = 0
    for (pid, finish), (qty, wanted) in counts.items():
        copies += qty
        row = dict(tcgplayerProductId=pid, requestedPrinting=wanted or None, quantity=qty,
                   status="outside_sample", marketUsdCents=None, lineUsdCents=None)
        rows.append(row)
        hit = hits.get(pid)
        if hit is None:
            continue
        for key in ("name", "edition", "collectorNumber", "printing", "basis", "asOf", "source", "card"):
            row[key] = hit[key]
        row["status"] = hit["status"]
        if finish and finish != " ".join((hit["printing"] or "").split()).casefold():
            row["status"] = "printing_mismatch"
        if row["status"] == "quoted":
            unit = hit["marketUsdCents"]
            row.update(marketUsdCents=unit, lineUsdCents=qty * unit)
            subtotal += qty * unit
            priced += qty
    return dict(checkedUTC=sample.get("checkedUTC"), products=len(ids), copies=copies,
                pricedCopies=priced, unpricedCopies=copies-priced,
                subtotalUsdCents=subtotal if priced else None,
                totalUsdCents=subtotal if priced == copies else None, rows=rows,
                fullCatalog=dict(signup="https://api.pull-price.com/signup?via=github",
                                 guide="https://api.pull-price.com/watchlist?via=github",
                                 requests=1,
                                 note="With a local key, run watchlist.py on the same CSV with --inventory. "
                                      "Check the finish first. Full catalog access does not guarantee a quote."))


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("file", help="UTF-8 CSV with tcgplayer_id and optional quantity and printing")
    args = parser.parse_args()
    try:
        with open(args.file, encoding="utf-8-sig", newline="") as src:
            result = preview(src)
    except ImportFailure as error:
        parser.exit(1, str(error) + "\n")
    except (OSError, HTTPException, csv.Error, UnicodeError):
        parser.exit(1, "Check the CSV and public checklist connection. No report produced.\n")
    except (KeyError, TypeError, ValueError):
        parser.exit(1, "Could not confirm the public checklist data. No report produced.\n")
    json.dump(result, sys.stdout, indent=2)
    print()


if __name__ == "__main__":
    main()
