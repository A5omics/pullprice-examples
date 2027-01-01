"""Price a plain-text Foundations list locally against one public checklist."""
import argparse
import json
import re
from pathlib import Path

from public_prices import download, lookup


def price(text, read=download, today=None):
    entries = []
    for line, raw in enumerate(text.splitlines(), 1):
        if not raw.strip():
            continue
        match = re.fullmatch(r"([1-9][0-9]{0,2})x?\s+([^#]+?)(?:\s*#([0-9]+))?", raw.strip())
        if not match or len(match[2].strip()) < 3 or len(match[2]) > 160 or len(entries) >= 250:
            raise ValueError(f"Line {line}: use quantity, name and optional #number (250 lines max)")
        entries.append((int(match[1]), match[2].strip(), match[3]))
    if not entries:
        raise ValueError("Empty deck")
    edition = "mtg-foundations"
    csv_text = read(edition)
    results = []
    total = priced = subtotal = 0
    cache = {}
    for qty, name, number in entries:
        total += qty
        key = name.casefold()
        if key not in cache:
            report = lookup(edition, name=name, read=lambda _: csv_text, today=today)
            cache[key] = [p for p in report["products"]
                          if p["name"].casefold() == key or p["name"].casefold().startswith(key + " (")]
        options = [p for p in cache[key] if not number or p["collectorNumber"] == number]
        row = dict(quantity=qty, name=name, number=number, lineUsdCents=None)
        if len(options) != 1:
            row.update(status="ambiguous" if options else "unmatched", choices=options)
        else:
            product = options[0]
            row.update(product)
            if product["status"] == "quoted":
                priced += qty
                row["lineUsdCents"] = qty * product["marketUsdCents"]
                subtotal += row["lineUsdCents"]
        results.append(row)
    return dict(source=report["source"], checkedUTC=report["checkedUTC"], copies=total,
                pricedCopies=priced, coverage=f"{priced}/{total}",
                subtotalUsdCents=subtotal if priced else None, lines=results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("deck", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(price(args.deck.read_text(encoding="utf-8-sig")), indent=2))
    except (ValueError, OSError) as error:
        parser.error(str(error))
