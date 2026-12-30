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


def _inspect(values, *, key=None):
    ids = prepare(values)["productIds"]
    rows = pullprice.get_quotes(ids, key=key, market_only=True, max_age_days=7)
    if [row.get("tcgplayerProductId") for row in rows] != ids:
        raise ValueError("Mismatched product IDs.")
    cards, review, unresolved = [], [], []
    for row in rows:
        pid, finish = row["tcgplayerProductId"], row.get("printing")
        status = row["status"]
        if status == "unknown_product" or finish is None or finish == "":
            if status == "quoted":
                raise ValueError("Missing printing on a quoted product.")
            unresolved.append(dict(productId=pid, reason="unknown_product" if status == "unknown_product"
                                   else "missing_printing", name=row.get("name"), setCode=row.get("setCode")))
            continue
        if not isinstance(finish, str) or not finish.isprintable() or len(finish) > 128:
            raise ValueError("Invalid headline printing.")
        cards.append(dict(productId=pid, cardId=row.get("id"), game=row.get("game"),
                          printing=finish, quantity=1))
        review.append(dict(productId=pid, name=row.get("name"), setCode=row.get("setCode"),
                           collectorNumber=row.get("collectorNumber"), printing=finish, status=status,
                           marketUSD=row["price"] if status == "quoted" else None,
                           marketDate=row.get("asOf") if status == "quoted" else None))
    if cards:
        selected, _ = _selection(cards)
        if len(selected) != len(cards):
            raise ValueError("Two products resolved to one UUID.")
    return cards, review, unresolved


def resolve(values, *, key=None):
    cards, review, excluded = _inspect(values, key=key)
    if excluded:
        ids = ", ".join(str(item["productId"]) for item in excluded)
        raise ValueError("No product or confirmed headline finish for " + ids
                         + ". Check https://api.pull-price.com/find or use --review to inspect the list.")
    return cards, review


def _destination(path):
    target = Path(path)
    if os.path.lexists(target):
        raise FileExistsError()
    return target


def _publish(cards, target):
    # Publish only a complete file and never replace an existing one, even in a race.
    with tempfile.TemporaryDirectory(dir=target.parent) as directory:
        staged = Path(directory) / "inventory.json"
        with open(staged, "x", encoding="utf-8", opener=lambda p, flags: os.open(p, flags, 0o600)) as out:
            json.dump(cards, out, indent=2)
            out.write("\n")
        os.link(staged, target)


def save(values, path, *, key=None):
    target = _destination(path)
    cards, review = resolve(values, key=key)
    _publish(cards, target)
    return review


def review_inventory(values, *, save_ready=None, key=None):
    """Report all exclusions. Only an explicit destination permits writing a subset."""
    target = _destination(save_ready) if save_ready is not None else None
    cards, ready, excluded = _inspect(values, key=key)
    written = 0
    if target is not None and cards:
        _publish(cards, target)
        written = len(cards)
    return dict(requested=len(ready) + len(excluded), complete=not excluded, written=written,
                quoted=sum(row["status"] == "quoted" for row in ready),
                ready=ready, excluded=excluded)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("products", nargs="+")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--review", action="store_true", help="Check printings with your API key without writing files")
    mode.add_argument("--save-ready", metavar="NEW_FILE", help="Save only identified printings and report exclusions")
    mode.add_argument("--save", metavar="NEW_FILE", help="Use a local API key to create a new inventory")
    args = parser.parse_args()
    try:
        if args.review or args.save_ready is not None:
            result = review_inventory(args.products, save_ready=args.save_ready)
        else:
            result = prepare(args.products) if args.save is None else save(args.products, args.save)
        print(json.dumps(result, indent=2, default=str))
        if args.save_ready is not None and not result["written"]:
            sys.exit("No confirmed printings. No file was created.")
    except FileExistsError:
        sys.exit("Choose a new inventory filename. Existing files are preserved.")
    except OSError:
        sys.exit("Check the destination directory and local file permissions.")
    except (ValueError, pullprice.PullPriceError) as error:
        sys.exit(str(error))
