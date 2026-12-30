"""Find a printed card number across seven sample sets and read current USD market quotes."""
import argparse
import json
import re
from pathlib import Path

from public_prices import SETS, HOST, download, lookup, normalized_title


def compare(number, name=None, *, read=download, today=None):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9./ -]{0,49}", number) or number != number.strip():
        raise ValueError("Use the exact printed collector number, including leading zeros.")
    term = normalized_title(name or "")
    if name is not None and (len(term.replace(" ", "")) < 3 or len(name) > 160):
        raise ValueError("Use at least three letters or digits from the title.")
    directory = Path(__file__).with_name("mcp") / "public-directory.json"
    rows = json.loads(directory.read_text(encoding="utf-8"))
    candidates = [(edition, pid, title) for edition, pid, num, title in rows
                  if num.lower() == number.lower() and term in normalized_title(title)]
    if len(candidates) > 10:
        raise ValueError("Too many matches. Narrow the search with --name.")
    if len({pid for _, pid, _ in candidates}) != len(candidates):
        raise ValueError("Ambiguous product identity. Check the web finder.")
    editions = list(dict.fromkeys(edition for edition, _, _ in candidates))
    if any(edition not in SETS for edition in editions):
        raise ValueError("Unknown checklist. Update the example files together.")
    feeds = {edition: lookup(edition, number, read=read, today=today) for edition in editions}
    if len({feed["checkedUTC"] for feed in feeds.values()}) > 1:
        raise ValueError("UTC date changed during comparison. Run again.")
    products = []
    for edition, pid, title in candidates:
        feed = feeds[edition]
        match = next((p for p in feed["products"] if p["tcgplayerProductId"] == pid), None)
        if match is None or match["name"] != title:
            raise ValueError("The checklist changed. Verify the printing in the web finder.")
        products.append(dict(edition=edition, source=feed["source"], **match))
    result = dict(sampleSets=len(SETS), matches=len(products), products=products,
                  finder=f"https://{HOST}/find")
    if products:
        result["checkedUTC"] = feeds[editions[0]]["checkedUTC"]
    if len(products) == 2:
        result["comparisonPreview"] = products[0]["preview"] + "&compare=" + str(products[1]["tcgplayerProductId"])
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("number", help="Exact collector number, such as 086/198")
    parser.add_argument("--name", help="Optional part of the card name, such as Cloud")
    args = parser.parse_args()
    try:
        print(json.dumps(compare(args.number, args.name), indent=2))
    except Exception:
        parser.exit(1, "Could not verify the comparison. Check the number, name and checklists at https://api.pull-price.com/find\n")
