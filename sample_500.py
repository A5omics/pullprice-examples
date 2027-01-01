"""Write a reproducible 500-ID inventory to stdout. No network or credentials."""
import csv
import json
from pathlib import Path
import sys

def sample():
    # Include a known printing, a regional example and an intentional lookup miss.
    rows = [(517045, 1, "Holofoil"), (109258, 1, ""), (999999999, 1, "")]
    seen = {row[0] for row in rows}
    directory = Path(__file__).with_name("mcp") / "public-directory.json"
    for _, product, _, _ in json.loads(directory.read_text(encoding="utf-8")):
        if type(product) is not int or not 0 < product < 10**9:
            raise ValueError("Unexpected product ID")
        if product not in seen:
            rows.append((product, 1, ""))
            seen.add(product)
        if len(rows) == 500:
            return rows
    raise ValueError("Sample directory has fewer than 500 distinct products")

if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["tcgplayer_id", "quantity", "printing"])
    writer.writerows(sample())
