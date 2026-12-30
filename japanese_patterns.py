"""Look up Japanese Pokémon cards locally. Only --history makes an API request."""
import argparse
import json
from pathlib import Path
import re
import unicodedata
from uuid import UUID

DATE = "2026-12-30"
DIRECTORY = Path(__file__).with_name(f"japanese-patterns-{DATE}.json")
SETS = {"sv2a": "sv2a-23599", "sv8a": "sv8a-23909",
        "sv11b": "sv11b-24349", "sv11w": "sv11w-24350"}
GAME = "pokemon-japan"
API = "https://api.pull-price.com"


def normalized(value):
    text = unicodedata.normalize("NFKD", value.casefold())
    return " ".join(re.findall(r"[^\W_]+", "".join(
        c for c in text if not unicodedata.combining(c) and c not in "’'")))


def directory():
    index = {}
    seen = set()
    for code, number, title, finish, pid, uid, slug in json.loads(DIRECTORY.read_text(encoding="utf-8")):
        if (code not in SETS.values() or not re.fullmatch(r"[0-9]{3}/[0-9]{3}", number)
                or not title or not title.isprintable() or finish not in ("Normal", "Holofoil", None)
                or type(pid) is not int or not 0 < pid < 10**9 or pid in index
                or str(UUID(uid)) != uid or uid in seen or not re.fullmatch("[a-z0-9_-]+", slug)):
            raise ValueError("Inconsistent directory. Download the matching files together.")
        seen.add(uid)
        label = title.removesuffix(" - " + number)
        pattern = next((p for p in ("Master Ball Pattern", "Poke Ball Pattern", "Mirror Foil")
                        if label.endswith(" (" + p + ")")), None)
        base = label.removesuffix(" (" + pattern + ")") if pattern else label
        base = base.removesuffix(" - " + number)
        index[pid] = dict(set=code, number=number, title=title, baseName=base, pattern=pattern,
                          printing=finish, product=pid, cardId=uid,
                          url=f"https://pull-price.com/cards/{GAME}/{code}/{slug}",
                          preview=f"{API}/try?via=github&product={pid}")
    return index


def compatible(a, b):
    return (a["product"] != b["product"] and a["baseName"] == b["baseName"]
            and a["set"] == b["set"] and a["number"] == b["number"]
            and a["pattern"] != b["pattern"]
            and all(c["printing"] == "Holofoil" if c["pattern"] else c["printing"] in ("Normal", "Holofoil")
                    for c in (a, b)))


def search(index, query, edition=None):
    if not query or len(query) > 120 or not query.isprintable():
        raise ValueError("Supply a name or exact printed number.")
    label, sep, number = query.partition("#")
    if not sep and re.fullmatch(r"[0-9]+/[0-9]+", label):
        number, label, sep = label, "", "#"
    number = number.strip()
    if sep and not re.fullmatch(r"[0-9]{3}/[0-9]{3}", number):
        raise ValueError("Keep all printed digits, for example 025/165.")
    term = normalized(label)
    if not term and (not number or label.strip()):
        raise ValueError("Use a card name or collector number.")
    code = SETS[edition] if edition else None
    hits = [c for c in index.values() if (not code or c["set"] == code)
            and (not number or c["number"] == number) and term in normalized(c["title"])]
    result = dict(matches=len(hits), candidates=hits[:25], truncated=len(hits) > 25,
                  finder=API + "/find?game=" + GAME + ("&set=" + code if code else ""))
    if not result["truncated"]:
        result["pairs"] = [[a["product"], b["product"]] for i, a in enumerate(hits)
                           for b in hits[i+1:] if compatible(a, b)]
    return result


def compare(index, ids, history=False):
    if len(ids) != 2 or any(type(i) is not int or i not in index for i in ids):
        raise ValueError("Choose two product IDs from the directory.")
    a, b = (index[i] for i in ids)
    if not compatible(a, b):
        raise ValueError("Confirm distinct treatments with matching title, set, number and known finishes.")
    result = dict(cards=[a, b], comparisonPreview=a["preview"] + "&compare=" + str(b["product"]),
                  signup=API + "/signup?via=github",
                  command=f"python3 japanese_patterns.py --compare {ids[0]} {ids[1]} --history")
    if not history:
        return result

    import pullprice
    series = pullprice.get_history(ids, days=30, observed_only=True)
    if len(series) != 2:
        raise ValueError("Incomplete history response.")
    values = []
    for card, row in zip((a, b), series):
        if (row.get("tcgplayerProductId") != card["product"] or row.get("cardId") != card["cardId"]
                or row.get("name") != card["title"] or row.get("game") != GAME
                or row.get("printing") != card["printing"] or row.get("days") != 30):
            raise ValueError("Missing or changed printing. Recheck the product IDs before comparing.")
        values.append({p["date"]: str(p["usd"]) for p in row["points"]
                       if p["observed"] and p["usd"] is not None})
    dates = sorted(values[0].keys() | values[1].keys())
    result["history"] = dict(days=30, currency="USD", basis="Observed averages may include listings",
                             productOrder=ids, observations=list(map(len, values)),
                             sharedDates=len(values[0].keys() & values[1].keys()),
                             rows=[dict(date=d, averages=[v.get(d) for v in values]) for d in dates])
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("query", nargs="?", help='Name, number or both, e.g. "Fan Rotom #131/187"')
    cli.add_argument("--set", type=str.lower, choices=SETS)
    cli.add_argument("--compare", nargs=2, metavar=("FIRST_ID", "SECOND_ID"))
    cli.add_argument("--history", action="store_true", help="Read 30 days using PULLPRICE_KEY with --compare")
    args = cli.parse_args()
    if args.history and not args.compare:
        cli.error("Select two confirmed IDs with --compare before requesting history.")
    if args.compare:
        if args.query or args.set or not all(re.fullmatch("[1-9][0-9]{0,8}", s) for s in args.compare):
            cli.error("Use --compare with two numeric product IDs only.")
    elif not args.query:
        cli.error("Enter a card name, printed number or --compare with two IDs.")
    try:
        cards = directory()
        output = (compare(cards, list(map(int, args.compare)), args.history) if args.compare
                  else search(cards, args.query, args.set))
        print(json.dumps(dict(directoryUTC=DATE, **output), ensure_ascii=False, indent=2))
    except (OSError, ImportError):
        cli.exit(1, "Check the local directory and pullprice.py from the same repository.\n")
    except ValueError as error:
        cli.exit(1, str(error) + "\n")
    except Exception:
        cli.exit(1, "Could not verify price history. Check API access and retry.\n")
