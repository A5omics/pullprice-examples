"""Read one public checklist for up to ten distinct product IDs."""
import json
from pathlib import Path
import runpy
import sys

# Load the same reader as the standalone example under Python isolated mode.
reader = runpy.run_path(str(Path(__file__).resolve().parent.parent / "public_prices.py"))


def batch(edition, ids, download=reader["download"]):
    return reader["lookup"](edition, products=ids, read=download)


if __name__ == "__main__":
    print(json.dumps(batch(sys.argv[1], [int(s) for s in sys.argv[2:]])))
