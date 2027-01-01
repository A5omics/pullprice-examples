"""Check selected product identities before using new headline prices. Python 3.10+."""
import argparse
import json
from pathlib import Path
from pullprice import get_quotes

FIELDS = ("id", "game", "setCode", "collectorNumber", "name", "printing")
SAMPLE = Path(__file__).with_name("identity-2027-01-01.json")


def index(rows):
    result = {}
    for item in rows:
        pid = item.get("tcgplayerProductId")
        if type(pid) is not int or not 0 < pid <= 999999999 or pid in result:
            raise ValueError("Expected distinct numeric product IDs.")
        result[pid] = item
    return result


def review(expected, received):
    """Return only identity conflicts. A match does not establish a price."""
    wanted, actual = index(expected), index(received)
    if actual.keys() - wanted.keys():
        raise ValueError("Response includes unrequested products.")
    changes = {}
    for pid, product in wanted.items():
        if not all(isinstance(product.get(k), str) and product[k].strip() for k in FIELDS):
            raise ValueError(f"Incomplete expected identity for {pid}")
        row = actual.get(pid)
        if not row or row.get("status") == "unknown_product":
            changes[pid] = ["missing"]
        else:
            fields = [k for k in FIELDS if row.get(k) != product[k]]
            if fields:
                changes[pid] = fields
    return changes


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Use PULLPRICE_KEY for one quote batch")
    args = parser.parse_args()
    sample = json.loads(SAMPLE.read_text(encoding="utf-8"))
    if not args.live:
        print("Offline example with an intentionally swapped printing")
        received = [dict(row) for row in sample]
        received[0]["printing"] = "Wrong finish"
        print(review(sample, received))
    else:
        result = review(sample, get_quotes(index(sample)))
        print(f"{len(sample)} requested, {len(result)} held for review")
        print(json.dumps(result))
        raise SystemExit(int(bool(result)))
