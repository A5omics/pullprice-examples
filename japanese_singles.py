"""Find 367 Japanese Pokémon singles by name or product ID when the feed lacks a number. No API key."""
import argparse
import csv
import json
from pathlib import Path
import re
import unicodedata

DIRECTORY = Path(__file__).with_name("japanese-singles-2026-12-30.csv")


def normalize(text):
    text = unicodedata.normalize("NFKD", text.casefold())
    text = "".join(c for c in text if not unicodedata.combining(c) and c not in "’'")
    return " ".join(re.findall(r"[^\W_]+", text))


def candidate(row):
    pid = int(row["tcgplayer_id"])
    return {"tcgplayerProductId": pid, "name": row["name"],
            "set": row["set_code"], "setName": row["set_name"],
            "url": row["card_url"],
            "preview": f"https://api.pull-price.com/try?via=github&product={pid}"}


def lookup_product(product):
    """Keep the requested identity separate from possible name collisions."""
    if not isinstance(product, str) or not re.fullmatch(r"[1-9][0-9]{0,8}", product):
        raise ValueError("Use a positive TCGplayer product ID of up to nine digits.")
    with DIRECTORY.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    hit = next((row for row in rows if row["tcgplayer_id"] == product), None)
    result = {"directoryUTC": "2026-12-30", "game": "pokemon-japan",
              "requestedId": int(product), "match": None, "sameName": []}
    if hit is None:
        result["finder"] = "https://api.pull-price.com/find"
    else:
        result["match"] = candidate(hit)
        result["sameName"] = [candidate(row) for row in rows
                              if row["name"] == hit["name"] and row != hit]
    return result


def search(name, set_code=None, exact=False):
    term = normalize(name)
    if not term or len(name) > 120 or not name.isprintable():
        raise ValueError("Choose a card name, for example Dunsparce.")
    with DIRECTORY.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    if set_code is not None and set_code not in {row["set_code"] for row in rows}:
        raise ValueError("Unknown set in this sample. Omit --set to see matching set codes.")
    matches = []
    for row in rows:
        if set_code is not None and row["set_code"] != set_code:
            continue
        key = normalize(row["name"])
        if (key != term if exact else term not in key):
            continue
        matches.append(candidate(row))
    result = {"directoryUTC": "2026-12-30", "game": "pokemon-japan",
              "matches": len(matches), "candidates": matches}
    if len(matches) == 2:
        second = matches[1]["tcgplayerProductId"]
        result["comparisonPreview"] = matches[0]["preview"] + f"&compare={second}"
    if not matches:
        result["finder"] = "https://api.pull-price.com/find"
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    choice = cli.add_mutually_exclusive_group(required=True)
    choice.add_argument("name", nargs="?")
    choice.add_argument("--product", help="Look up one TCGplayer product ID")
    cli.add_argument("--set", dest="set_code", help="Restrict to a set code such as dp2-25007")
    cli.add_argument("--exact", action="store_true", help="Require a full normalized name")
    args = cli.parse_args()
    if args.product is not None and (args.set_code is not None or args.exact):
        cli.error("--set and --exact only apply to name searches.")
    try:
        data = (lookup_product(args.product) if args.product is not None
                else search(args.name, args.set_code, args.exact))
        print(json.dumps(data, ensure_ascii=False, indent=2))
    except ValueError as error:
        cli.error(str(error))
