"""Read one public checklist for up to ten distinct product IDs."""
from datetime import datetime, timezone
import json
from pathlib import Path
import runpy
import sys

# Load the same reader as the standalone example under Python isolated mode.
reader = runpy.run_path(str(Path(__file__).resolve().parent.parent / "public_prices.py"))


def batch(edition, ids, download=reader["download"]):
    if (edition not in reader["SETS"] or not 1 <= len(ids) <= 10
            or any(type(i) is not int or not 1 <= i <= 999999999 for i in ids)
            or len(set(ids)) != len(ids)):
        raise ValueError("Use one set and 1 to 10 distinct product IDs.")
    checklist = download(edition)
    today = datetime.now(timezone.utc).date()
    products, missing = [], []
    for pid in ids:
        result = reader["lookup"](edition, product=pid, read=lambda _: checklist, today=today)
        if result["matches"]:
            products.extend(result["products"])
        else:
            missing.append(pid)
    return dict(source=result["source"], checkedUTC=today.isoformat(), matches=len(products),
                products=products, missingProductIds=missing)


if __name__ == "__main__":
    print(json.dumps(batch(sys.argv[1], [int(s) for s in sys.argv[2:]])))
