"""Find a name, printed number or TCGplayer ID across seven sample sets and read current USD market quotes."""
import argparse
import json
import re
import sys
from functools import lru_cache
from datetime import datetime, timezone
from pathlib import Path

if __package__:
    from .public_prices import SETS, HOST, download, lookup, normalized_title
else:
    from public_prices import SETS, HOST, download, lookup, normalized_title


def product_id(text):
    """Extract a decimal ID locally. Never request the pasted URL or copy its tracking fields."""
    if isinstance(text, str) and len(text) <= 512 and text.isprintable() and "\\" not in text:
        if re.fullmatch(r"[1-9][0-9]{0,8}", text):
            return int(text)
        match = re.fullmatch(
            r"https://(?:www\.)?tcgplayer\.com/product/([1-9][0-9]{0,8})"
            r"(?:/[a-z0-9_-]+)?/?(?:[?#]\S*)?", text, re.ASCII | re.IGNORECASE)
        if match:
            return int(match[1])
    raise ValueError("Use a numeric ID or direct HTTPS TCGplayer product link.")


class OutsideSample(ValueError):
    """A directory miss is not proof of missing coverage in the full catalog."""

    def __init__(self, ids, missing):
        if not 1 <= len(ids) <= 10 or any(type(i) is not int or not 1 <= i <= 999999999 for i in ids):
            raise ValueError("Expected numeric TCGplayer product IDs.")
        super().__init__("An ID is outside the seven sample sets. Check the full catalog.")
        self.report = dict(status="outside_sample", sampleSets=len(SETS), matches=0, products=[],
                           outsideProductIds=missing, finder=f"https://{HOST}/find",
                           next="Check each product and finish in the full catalog. No prices returned.")
        signup = f"https://{HOST}/signup?via=github"
        if len(ids) <= 2:
            self.report["preview"] = f"https://{HOST}/try?via=github&product=" + "&compare=".join(map(str, ids))
            signup = self.report["preview"] + "#selected-api"
        api = dict(signup=signup, productIds=list(ids))
        self.report["api"] = api
        if sys.version_info < (3, 10):
            api["setup"] = "Open signup in a browser. Full catalog commands require Python 3.10 or later."
            return
        products = " ".join(map(str, ids))
        api.update(prices="python3 pullprice.py " + products,
                   inventory="python3 product_inventory.py --save cards.json " + products,
                   history="python3 pullprice.py --history 30 --observed-only " + products,
                   setup="Open api.signup and set PULLPRICE_KEY locally. Only IDs are used. Verify the set "
                         "and printing before using prices. Daily averages can include listings.")
        self.report["next"] = ("No sample prices returned. Use api.prices or api.history to check all requested "
                               "IDs in order. Use api.inventory to create a new local cards.json after reviewing the IDs. For three or more IDs the signup form opens without a selection.")


@lru_cache(maxsize=1)
def _identities():
    """Index the bundled identities once per process. Never cache live prices."""

    path = Path(__file__).with_name("mcp") / "public-directory.json"
    rows = json.loads(path.read_text(encoding="utf-8"))
    if (len({row[1] for row in rows}) != len(rows) or not rows
            or any(edition not in SETS or type(pid) is not int or not 1 <= pid <= 999999999
                   for edition, pid, _, _ in rows)):
        raise ValueError("Check the directory and example versions.")
    return tuple(tuple(row) for row in rows)


@lru_cache(maxsize=1)
def _catalog():
    # Product and exact number lookups do not need to normalize 3,000+ names.
    return tuple((row, normalized_title(row[3])) for row in _identities())


def directory():
    # Expose independent copies so a caller cannot edit the shared search index.
    return [list(row) for row in _identities()]


def identity(row):
    edition, pid, number, title = row
    return dict(edition=edition, tcgplayerProductId=pid, collectorNumber=number, name=title)


def _search(rows, page, edition):
    counts = {}
    for key, *_ in rows:
        counts[key] = counts.get(key, 0) + 1
    if edition is not None:
        rows = [row for row in rows if row[0] == edition]
    start = (page - 1) * 20
    if start and start >= len(rows):
        raise ValueError("Page outside results. Start at page 1.")
    more = start + 20 < len(rows)
    if more:
        hint = f"Use --page {page + 1} with the same search, or choose --set from setCounts and start at page 1."
    elif rows:
        hint = "Confirm the set and number, then run with --products and the selected IDs."
    elif counts:
        hint = "No match in this set. Choose another set from setCounts."
    else:
        hint = "Search the full catalog in the finder."
    return dict(sampleSets=len(SETS), matches=len(rows), candidates=[identity(r) for r in rows[start:start + 20]],
                setCounts=counts, edition=edition, page=page, nextPage=page + 1 if more else None,
                truncated=len(rows) > 20, finder=f"https://{HOST}/find", next=hint)


def _padded(rows, number):
    parts = re.fullmatch(r"([0-9]{1,3})/([0-9]{1,4})", number)
    if not parts:
        return []
    options = {parts[1].zfill(width) + "/" + parts[2] for width in range(len(parts[1])+1, 5)}
    return [identity(row) for row in rows if row[2] in options]


def _short_number(rows, code):
    """Suggest Pokémon fractions only after a named search misses. Never quote a partial number."""
    if not re.fullmatch(r"[1-9][0-9]{0,3}|0[0-9]{1,3}", code):
        return []
    options = []
    for row in rows:
        if not row[0].startswith("pokemon-") or not re.fullmatch(r"[0-9]{1,4}/[0-9]{1,4}", row[2]):
            continue
        printed = row[2].split("/")[0]
        if printed == code or printed.lstrip("0") == code:
            options.append(identity(row))
    return options


def _number_clue(name, rows, edition):
    # A number may be part of a title. Suggestions must never trigger a price request.
    clue = re.fullmatch(
        r"(.+?)\s+([a-z]{0,6}[0-9]{1,6} ?// ?[a-z]{0,6}[0-9]{1,6}|"
        r"[a-z]{0,6}[0-9]{1,6}(?:-?[a-z])?|[0-9]{1,4}/[0-9]{1,4})", name.strip(), re.I)
    if not clue:
        return []
    title, code = normalized_title(clue[1]), clue[2].lower()
    if len(title.replace(" ", "")) < 3:
        return []
    # Exclude every literal hit, including hits on other pages.
    seen = {row[1] for row in rows if edition is None or row[0] == edition}
    eligible = [row for row, key in _catalog() if (edition is None or row[0] == edition)
                and title in key and row[1] not in seen]
    exact = [identity(row) for row in eligible if row[2].lower() == code]
    return exact if exact or seen else (_padded(eligible, code) or _short_number(eligible, code))


def _with_history(result, products):
    # The web form accepts at most two IDs. Never preselect a partial list.
    signup = f"https://{HOST}/signup?via=github"
    if len(products) == 1:
        signup = result["products"][0]["preview"] + "#selected-api"
    elif len(products) == 2:
        signup = result["comparisonPreview"] + "#selected-api"
    if sys.version_info < (3, 10):
        result["history"] = dict(
            signup=signup,
            setup="Open signup in a browser. The Python history command requires Python 3.10 or later.")
        return result
    result["history"] = dict(
        signup=signup,
        setup="Set PULLPRICE_KEY locally. Daily averages can include listings. Leave missing days blank.",
        command="python3 pullprice.py --history 30 --observed-only " + " ".join(map(str, products)))
    return result


def compare(number=None, name=None, *, products=None, page=None, edition=None, read=download, today=None):
    """Discover locally. Only exact collector numbers or confirmed IDs fetch prices."""
    if edition is not None and (not isinstance(edition, str) or edition not in SETS or products is not None):
        raise ValueError("Choose a public set for name or collector number searches only.")
    if page is not None and (products is not None or number is not None or not isinstance(name, str)
                             or "#" in name or type(page) is not int or page < 1):
        raise ValueError("Use a positive page only with name-only discovery.")
    if products is not None:
        if (number is not None or name is not None or not isinstance(products, (tuple, list))
                or not 1 <= len(products) <= 10
                or any(type(pid) is not int or not 1 <= pid <= 999999999 for pid in products)
                or len(set(products)) != len(products)):
            raise ValueError("Use only 1 to 10 distinct numeric product IDs.")
        index = {row[1]: row for row in _identities()}
        missing = [pid for pid in products if pid not in index]
        if missing:
            raise OutsideSample(products, missing)
        result = quotes([index[pid] for pid in products], read, today)
        return _with_history(result, products)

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
    rows = [row for row, key in _catalog() if term in key] if term else _identities()
    if number is None:
        result = _search(rows, page or 1, edition)
        suggestions = _number_clue(name, rows, edition)
        if suggestions:
            result["numberSuggestions"] = suggestions
            hint = "Check numberSuggestions for other possible printings. Confirm the set, number and finish before using --products."
            result["next"] = (result["next"] + " " if result["nextPage"] else "") + hint
        return result
    if edition is not None:
        rows = [row for row in rows if row[0] == edition]
    candidates = [row for row in rows if row[2].lower() == number.lower()]
    if len(candidates) > 10:
        raise ValueError("Too many matches. Narrow the search with --name.")
    result = quotes(candidates, read, today)
    if edition is not None:
        result["edition"] = edition
        if len(candidates) == 1:
            return _with_history(result, [candidates[0][1]])
        if candidates:
            result["next"] = "Multiple products share this number. Confirm the treatment before using --products."
        else:
            result["next"] = "No exact match in this set. Check the number or search again without --set."
    if not candidates:
        suggestions = _padded(rows, number)
        if suggestions:
            result["numberSuggestions"] = suggestions
            result["next"] = "No exact match. Check the leading zeros and set before using --products."
        elif term:
            short = _short_number(rows, number)
            if short:
                result["numberSuggestions"] = short
                result["next"] = ("No exact match. Check the full collector number, set and finish in "
                                  "numberSuggestions before using --products.")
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


class UnconfirmedPrinting(ValueError):
    """An identified public page alone cannot authorize a price comparison."""

    def __init__(self, cards):
        super().__init__("Check the product and finish for each selected card.")
        reasons = {
            "missing_printing": "The page has no confirmed finish.",
            "missing_product": "The page has no product ID.",
            "related_card": "A related card may describe a different printing.",
        }
        self.report = dict(
            status="unconfirmed_printing", matches=0, products=[],
            selection=[dict(position=i, status=c["status"], reason=reasons.get(c["status"])) for i, c in enumerate(cards, 1)],
            finder=f"https://{HOST}/find",
            next="Leave prices unknown. Check flagged links in the finder or retry an identified card separately."
        )


def compare_links(links, *, read=download, today=None, page_read=None):
    """Verify the public page and checklist agree before returning a quote."""
    if __package__:
        from . import card_links
    else:
        import card_links

    cards = card_links.resolve(links, **({} if page_read is None else {"read": page_read}))
    if any(card["status"] != "identified" for card in cards):
        raise UnconfirmedPrinting(cards)
    commands = card_links.api_commands(cards)
    pages = json.loads((Path(__file__).with_name("mcp") / "public-pages.json").read_text(encoding="utf-8"))
    paths = set(pages.values())
    selected = []
    for card in cards:
        expected = pages.get(str(card["productId"]))
        if expected is not None or card["url"] in paths:
            if expected != card["url"]:
                raise ValueError("The saved product and page disagree. Check the printing.")
            selected.append(card)
    # A mixed pair must still verify its in-directory printing. Never return
    # half a comparison as a complete result or infer a price from page text.
    result = compare(products=[c["productId"] for c in selected], read=read, today=today) if selected else None
    for card, quote in zip(selected, result["products"] if result else [], strict=True):
        if (card["url"] != quote["card"] or card["printing"] != quote["printing"]
                or card["number"] != quote["collectorNumber"] or card["productId"] != quote["tcgplayerProductId"]):
            raise ValueError("Card and checklist disagree. Verify the exact printing.")
        quote.update(cardId=card["cardId"], setName=card["setName"])
    if len(selected) != len(cards):
        result = dict(status="outside_sample", sampleSets=len(SETS), matches=0, products=[],
                      outsideProductIds=[c["productId"] for c in cards if c not in selected],
                      cards=cards, preview=card_links.preview(cards),
                      next="This selection extends beyond the public checklists. Preview the full selection "
                           "or use api.prices or api.history with a local key. No prices returned.")
    result["api"] = commands
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("number", nargs="?", help="Exact collector number, such as 086/198")
    parser.add_argument("--name", help="Search locally by title. A trailing number suggests printings. Use # before an exact number to fetch prices.")
    parser.add_argument("--products", nargs="+", help="1 to 10 distinct IDs or direct HTTPS TCGplayer product links")
    parser.add_argument("--links", nargs="+", help="One or two PullPrice card URLs. Public quotes cover seven sets")
    parser.add_argument("--page", type=int, help="Name search page, starting at 1 (20 results each)")
    parser.add_argument("--set", dest="edition", choices=sorted(SETS), help="Limit a name or collector number search to one public set")
    args = parser.parse_args()
    if args.products and args.edition is not None:
        parser.error("Use --set with a name or collector number, not --products.")
    if args.links:
        if any(v is not None for v in (args.products, args.name, args.number, args.page, args.edition)):
            parser.error("Use --links on its own.")
        try:
            print(json.dumps(compare_links(args.links), indent=2))
        except UnconfirmedPrinting as error:
            parser.exit(1, json.dumps(error.report) + "\n")
        except Exception:
            parser.exit(1, "Could not verify the card links. Check the URLs, product IDs and finishes "
                        "at https://api.pull-price.com/find and retry.\n")
        sys.exit(0)
    try:
        ids = None
        if args.products:
            try:
                ids = [product_id(value) for value in args.products]
            except ValueError:
                parser.exit(1, "Use a numeric ID or a direct https://www.tcgplayer.com/product/ID link.\n")
            if len(ids) > 10 or len(set(ids)) != len(ids):
                parser.exit(1, "Use up to ten distinct TCGplayer products.\n")
        result = compare(args.number, args.name, products=ids, page=args.page, edition=args.edition)
        if args.products and any("/" in value for value in args.products):
            result["linkScope"] = ("Only product IDs were used. Check the returned printing. Link filters for "
                                   "condition, language and finish do not select the quote.")
        print(json.dumps(result, indent=2))
    except OutsideSample as error:
        parser.exit(1, json.dumps(error.report) + "\n")
    except Exception:
        if args.page is not None:
            parser.exit(1, "Check --name without a collector number, start at --page 1 and choose --set from setCounts.\n")
        parser.exit(1, "Could not verify the comparison. Check the number, name and checklists at https://api.pull-price.com/find\n")
