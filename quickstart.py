"""Find a name, printed number or TCGplayer ID across seven sample sets and read current USD market quotes."""
import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from public_prices import SETS, HOST, download, lookup, normalized_title


def directory():
    path = Path(__file__).with_name("mcp") / "public-directory.json"
    rows = json.loads(path.read_text(encoding="utf-8"))
    if (len({row[1] for row in rows}) != len(rows) or not rows
            or any(edition not in SETS or type(pid) is not int or not 1 <= pid <= 999999999
                   for edition, pid, _, _ in rows)):
        raise ValueError("Check the directory and example versions.")
    return rows


def identity(row):
    edition, pid, number, title = row
    return dict(edition=edition, tcgplayerProductId=pid, collectorNumber=number, name=title)


def compare(number=None, name=None, *, products=None, read=download, today=None):
    """Discover locally. Only exact collector numbers or confirmed IDs fetch prices."""
    if products is not None:
        if (number is not None or name is not None or not isinstance(products, (tuple, list))
                or not 1 <= len(products) <= 10
                or any(type(pid) is not int or not 1 <= pid <= 999999999 for pid in products)
                or len(set(products)) != len(products)):
            raise ValueError("Use only 1 to 10 distinct numeric product IDs.")
        index = {row[1]: row for row in directory()}
        if any(pid not in index for pid in products):
            raise ValueError("An ID is outside the seven sample sets. Check the full catalog.")
        result = quotes([index[pid] for pid in products], read, today)
        if sys.version_info < (3, 10):
            result["history"] = dict(setup="Price history requires Python 3.10 or later. Rerun this lookup with a supported interpreter.")
            return result
        result["history"] = dict(
            signup=f"https://{HOST}/signup?via=github",
            setup="Set PULLPRICE_KEY locally. Daily averages can include listings. Leave missing days blank.",
            command="python3 pullprice.py --history 30 --observed-only " + " ".join(map(str, products)))
        return result

    if number is None and name is None:
        raise ValueError("Enter a collector number, --name or --products.")
    if name is not None and (not isinstance(name, str) or not name.isprintable() or len(name) > 160):
        raise ValueError("Use a card name of up to 160 characters.")
    if name and "#" in name:
        if number is not None:
            raise ValueError("Specify the number only once.")
        name, _, suffix = name.partition("#")
        number = suffix.strip()
    if number is not None and (not isinstance(number, str) or number != number.strip()
                               or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9./ -]{0,49}", number)):
        raise ValueError("Use the exact printed collector number, including leading zeros.")
    term = normalized_title(name or "")
    if name is not None and len(term.replace(" ", "")) < 3:
        raise ValueError("Use at least three letters or digits from the title.")
    rows = [row for row in directory() if not term or term in normalized_title(row[3])]
    if number is None:
        return dict(sampleSets=len(SETS), matches=len(rows), candidates=[identity(r) for r in rows[:20]],
                    truncated=len(rows) > 20, finder=f"https://{HOST}/find",
                    next=("Confirm the set and number, then run with --products and the selected IDs."
                          if rows else "Search the full catalog in the finder."))
    candidates = [row for row in rows if row[2].lower() == number.lower()]
    if len(candidates) > 10:
        raise ValueError("Too many matches. Narrow the search with --name.")
    result = quotes(candidates, read, today)
    parts = re.fullmatch(r"([0-9]{1,3})/([0-9]{1,4})", number)
    if not candidates and parts:
        options = {parts[1].zfill(width) + "/" + parts[2] for width in range(len(parts[1])+1, 5)}
        suggestions = [identity(row) for row in rows if row[2] in options]
        if suggestions:
            result["numberSuggestions"] = suggestions
            result["next"] = "No exact match. Check the leading zeros and set before using --products."
    return result


def _checklists(groups, read, today):
    def fetch(edition):
        return lookup(edition, products=groups[edition], read=read, today=today)

    # Custom readers may have shared state. Only the built-in HTTPS reader
    # opens an independent connection per set and can safely overlap work.
    if len(groups) < 2 or read is not download:
        return {edition: fetch(edition) for edition in groups}

    from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
    editions = iter(groups)
    feeds = {}
    with ThreadPoolExecutor(max_workers=2) as pool:
        pending = {}
        while True:
            while len(pending) < 2:
                edition = next(editions, None)
                if edition is None:
                    break
                pending[pool.submit(fetch, edition)] = edition
            if not pending:
                return feeds
            done, _ = wait(pending, return_when=FIRST_COMPLETED)
            for task in done:
                feeds[pending.pop(task)] = task.result()


def quotes(candidates, read, today):
    groups = {}
    for edition, pid, _, _ in candidates:
        groups.setdefault(edition, []).append(pid)
    feeds = _checklists(groups, read, today)
    checked = (today or datetime.now(timezone.utc).date()).isoformat()
    if any(feed["checkedUTC"] != checked for feed in feeds.values()):
        raise ValueError("UTC date changed during comparison. Run again.")
    products = []
    for edition, pid, number, title in candidates:
        feed = feeds[edition]
        match = next((p for p in feed["products"] if p["tcgplayerProductId"] == pid), None)
        if match is None or match["name"] != title or match["collectorNumber"] != number:
            raise ValueError("The checklist changed. Verify the printing in the web finder.")
        products.append(dict(edition=edition, source=feed["source"], **match))
    result = dict(sampleSets=len(SETS), matches=len(products), products=products,
                  finder=f"https://{HOST}/find")
    if products:
        result["checkedUTC"] = feeds[candidates[0][0]]["checkedUTC"]
    if len(products) == 2:
        result["comparisonPreview"] = products[0]["preview"] + "&compare=" + str(products[1]["tcgplayerProductId"])
    return result


def compare_links(links, *, read=download, today=None, page_read=None):
    """Verify the public page and checklist agree before returning a quote."""
    import card_links

    cards = card_links.resolve(links, **({} if page_read is None else {"read": page_read}))
    inventory = card_links.inventory(cards)
    ids = [item["productId"] for item in inventory]
    result = compare(products=ids, read=read, today=today)
    for card, quote in zip(cards, result["products"], strict=True):
        if (card["url"] != quote["card"] or card["printing"] != quote["printing"]
                or card["number"] != quote["collectorNumber"] or card["productId"] != quote["tcgplayerProductId"]):
            raise ValueError("Card and checklist disagree. Verify the exact printing.")
        quote.update(cardId=card["cardId"], setName=card["setName"])
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("number", nargs="?", help="Exact collector number, such as 086/198")
    parser.add_argument("--name", help="Optional part of the card name, such as Cloud")
    parser.add_argument("--products", nargs="+", help="1 to 10 confirmed TCGplayer IDs across sample sets")
    parser.add_argument("--links", nargs="+", help="One or two PullPrice card URLs in the seven public sets")
    args = parser.parse_args()
    if args.links:
        if args.products or args.name is not None or args.number is not None:
            parser.error("Use --links on its own.")
        try:
            print(json.dumps(compare_links(args.links), indent=2))
        except Exception:
            parser.exit(1, "Could not verify the links against the seven public sets. "
                        "For other sets use card_links.py or https://api.pull-price.com/collection-value\n")
        sys.exit(0)
    try:
        ids = None
        if args.products:
            if any(not re.fullmatch(r"[1-9][0-9]{0,8}", value) for value in args.products):
                raise ValueError("Invalid product ID.")
            ids = [int(value) for value in args.products]
        print(json.dumps(compare(args.number, args.name, products=ids), indent=2))
    except Exception:
        parser.exit(1, "Could not verify the comparison. Check the number, name and checklists at https://api.pull-price.com/find\n")
