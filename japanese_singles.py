"""Find 367 Japanese Pokémon singles by name when the feed lacks a number. No API key."""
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
        pid = int(row["tcgplayer_id"])
        matches.append({"tcgplayerProductId": pid, "name": row["name"],
                        "set": row["set_code"], "setName": row["set_name"],
                        "url": row["card_url"],
                        "preview": f"https://api.pull-price.com/try?via=github&product={pid}"})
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
    cli.add_argument("name")
    cli.add_argument("--set", dest="set_code", help="Restrict to a set code such as dp2-25007")
    cli.add_argument("--exact", action="store_true", help="Require a full normalized name")
    try:
        print(json.dumps(search(**vars(cli.parse_args())), ensure_ascii=False, indent=2))
    except ValueError as error:
        cli.error(str(error))
