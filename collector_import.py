"""Turn set and collector numbers into a reviewed watchlist.py inventory."""
import argparse
import csv
import io
import json
from pathlib import Path
import re

import pullprice as api

HEADER = ["game", "set_code", "collector_number", "quantity", "printing"]


def read_list(stream):
    reader = csv.reader(stream, strict=True)
    if next(reader, []) != HEADER:
        raise ValueError("Use exactly the headers in collector_numbers.csv.")
    rows = []
    for row in reader:
        if not row:
            continue
        if len(row) != len(HEADER):
            raise ValueError(f"Wrong column count on line {reader.line_num}.")
        game, code, number, qty, finish = [s.strip() for s in row]
        if (not all(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,63}", v) for v in (game, code))
                or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 ./-]{0,49}", number)
                or not re.fullmatch(r"[0-9]{1,7}", qty) or not 1 <= int(qty) <= 1000000
                or not finish or not finish[0].isalnum() or not finish.isprintable() or len(finish) > 80):
            raise ValueError(f"Check codes, number, quantity and required finish on line {reader.line_num}.")
        rows.append(((game, code, number), int(qty), " ".join(finish.split())))
        if len(rows) > 100:
            raise ValueError("Split the file into batches of at most 100 rows.")
    if not rows:
        raise ValueError("Supply at least one row.")
    return rows


def convert(rows, ask=input, show=print):
    cache, chosen = {}, []
    for identity, qty, finish in rows:
        if identity not in cache:
            cache[identity] = api.find_printings(*identity)
        show(f"{' / '.join(identity)} · {qty} × {finish}")
        choices = {}
        for card in cache[identity]:
            pid = card.get("tcgplayerProductId")
            finishes = [p["printing"] for p in card["prices"]]
            show(json.dumps(dict(product=pid, name=card["name"], rarity=card.get("rarity"),
                                 finishes=finishes, url=card.get("url"))))
            if pid and any(" ".join(f.split()).casefold() == finish.casefold() for f in finishes):
                choices.setdefault(str(pid), []).append(card)
        allowed = {pid: group[0] for pid, group in choices.items() if len(group) == 1}
        if not allowed:
            raise ValueError("No distinct product with this finish. Check the number and variant.")
        pick = ask("Enter the matching product ID (" + ", ".join(allowed) + ") or Enter to cancel: ").strip()
        if pick not in allowed:
            raise ValueError("No valid selection. No inventory written.")
        chosen.append((allowed[pick], qty, finish))

    ids = list(dict.fromkeys(card["tcgplayerProductId"] for card, _, _ in chosen))
    quotes = {q["tcgplayerProductId"]: q for q in api.get_quotes(ids)}
    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["tcgplayer_id", "quantity", "printing"])
    for card, qty, finish in chosen:
        pid = card["tcgplayerProductId"]
        q = quotes.get(pid, {})
        if (any(q.get(k) != card[k] for k in ("id", "game", "collectorNumber"))
                or q.get("setCode") != card["set"]["code"]
                or not isinstance(q.get("printing"), str)
                or " ".join(q["printing"].split()).casefold() != finish.casefold()):
            raise ValueError(f"Product {pid} does not resolve to the selected card and finish. No inventory written.")
        writer.writerow([pid, qty, finish])
    return output.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("source", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="Validate the input offline.")
    mode.add_argument("-o", "--output", type=Path, help="Write a new inventory after review.")
    args = parser.parse_args()
    try:
        with args.source.open(encoding="utf-8-sig", newline="") as src:
            rows = read_list(src)
        searches = len({key for key, _, _ in rows})
        print(f"{len(rows)} rows, {searches} distinct searches. Budget at least {searches + 1} calls including verification.")
        if args.check:
            return
        if args.output.exists():
            raise ValueError("Choose a new output filename.")
        data = convert(rows)
        with args.output.open("x", encoding="utf-8", newline="") as out:
            out.write(data)
        print("Inventory written. Use watchlist.py --inventory to check current price coverage.")
    except (OSError, csv.Error, EOFError, ValueError, api.PullPriceError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
