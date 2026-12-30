"""Turn 1–100 TCGplayer product IDs or links into a reusable PullPrice inventory."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

import pullprice
from quickstart import product_id
from uuid_prices import _selection


def prepare(values):
    ids = [product_id(v) for v in values]
    if not 1 <= len(ids) <= 100 or len(set(ids)) != len(ids):
        raise ValueError("Use 1 to 100 distinct TCGplayer IDs. Set quantities after import.")
    signup = "https://api.pull-price.com/signup?via=github"
    if len(ids) <= 2:
        signup = ("https://api.pull-price.com/try?via=github&product="
                  + "&compare=".join(map(str, ids)) + "#selected-api")
    return dict(productIds=ids, signup=signup, requestsBeforeRetries=1,
                next="Set PULLPRICE_KEY locally. Confirm each headline printing before tracking it.",
                command="python3 product_inventory.py --save cards.json " + " ".join(map(str, ids)))


def resolve(values, *, key=None):
    ids = prepare(values)["productIds"]
    rows = pullprice.get_quotes(ids, key=key, market_only=True, max_age_days=7)
    if [row.get("tcgplayerProductId") for row in rows] != ids:
        raise ValueError("Mismatched product IDs.")
    cards, review, unresolved = [], [], []
    for row in rows:
        pid, finish = row["tcgplayerProductId"], row.get("printing")
        status = row["status"]
        if status == "unknown_product" or not isinstance(finish, str) or not finish.strip():
            unresolved.append(str(pid))
            continue
        if not finish.isprintable() or len(finish) > 128:
            raise ValueError("Invalid headline printing.")
        cards.append(dict(productId=pid, cardId=row.get("id"), game=row.get("game"),
                          printing=finish, quantity=1))
        review.append(dict(productId=pid, name=row.get("name"), setCode=row.get("setCode"),
                           collectorNumber=row.get("collectorNumber"), printing=finish, status=status,
                           marketUSD=row["price"] if status == "quoted" else None,
                           marketDate=row.get("asOf") if status == "quoted" else None))
    if unresolved:
        raise ValueError("No product or confirmed headline finish for " + ", ".join(unresolved)
                         + ". Check https://api.pull-price.com/find before retrying.")
    selected, _ = _selection(cards)
    if len(selected) != len(cards):
        raise ValueError("Two products resolved to one UUID.")
    return cards, review


def save(values, path, *, key=None):
    target = Path(path)
    if os.path.lexists(target):
        raise FileExistsError()
    cards, review = resolve(values, key=key)
    # Publish only a complete file and never replace an existing one, even in a race.
    with tempfile.TemporaryDirectory(dir=target.parent) as directory:
        staged = Path(directory) / "inventory.json"
        with open(staged, "x", encoding="utf-8", opener=lambda p, flags: os.open(p, flags, 0o600)) as out:
            json.dump(cards, out, indent=2)
            out.write("\n")
        os.link(staged, target)
    return review


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("products", nargs="+")
    parser.add_argument("--save", metavar="NEW_FILE", help="Use a local API key to create a new inventory")
    args = parser.parse_args()
    try:
        result = prepare(args.products) if args.save is None else save(args.products, args.save)
        print(json.dumps(result, indent=2, default=str))
    except FileExistsError:
        sys.exit("Choose a new inventory filename. Existing files are preserved.")
    except OSError:
        sys.exit("Check the destination directory and local file permissions.")
    except (ValueError, pullprice.PullPriceError) as error:
        sys.exit(str(error))
