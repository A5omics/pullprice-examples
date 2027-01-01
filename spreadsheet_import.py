"""Convert selected spreadsheet columns to a PullPrice watchlist locally (Python 3.10+)."""
import argparse
import csv
import io
import json
import os
from pathlib import Path
import re
import tempfile

from quickstart import product_id
from watchlist import load_csv, ImportFailure


def normalize(value):
    return " ".join(value.split()).casefold()


def convert(source, product, quantity, finish):
    reader = csv.reader(source, strict=True)
    header = [normalize(h) for h in next(reader, [])]
    selected = [normalize(h) for h in (product, quantity, finish) if h is not None]
    if not selected or not all(selected) or len(set(selected)) != len(selected):
        raise ValueError("Choose separate, nonempty columns for each field.")
    if any(header.count(h) != 1 for h in selected):
        raise ValueError("Each selected column must occur exactly once in the header.")
    if "sku" in selected[0] or "condition" in selected[0]:
        raise ValueError("Choose a TCGplayer product ID or product link column. SKU IDs cannot be converted.")
    col = [header.index(normalize(h)) if h is not None else None for h in (product, quantity, finish)]
    totals, problems = {}, []
    rows = errors = links = 0
    for row in reader:
        if not row:
            continue
        rows += 1
        issue = None
        if len(row) != len(header):
            issue = "column count"
        else:
            raw = row[col[0]].strip()
            try:
                pid = product_id(raw)
            except ValueError:
                issue = "product ID or link"
            qty = row[col[1]].strip() if quantity is not None else "1"
            label = " ".join(row[col[2]].split()) if finish is not None else ""
            if not issue and (not re.fullmatch("[0-9]{1,7}", qty) or not 1 <= int(qty) <= 1000000):
                issue = "quantity"
            if not issue and finish is not None and (not label or not label[0].isalnum()
                                                      or len(label) > 80 or not label.isprintable()):
                issue = "finish"
        if not issue:
            key = (pid, label.casefold())
            count, first = totals.get(key, (0, label))
            if count + int(qty) > 1000000:
                issue = "combined quantity over 1000000"
        if issue:
            errors += 1
            if len(problems) < 10:
                problems.append(f"line {reader.line_num} ({issue})")
            continue
        links += int(not raw.isdigit())
        totals[key] = (count + int(qty), first)
    if errors:
        raise ValueError(f"{errors} invalid row(s). Check " + ", ".join(problems) + ". No file written.")
    if not totals:
        raise ValueError("No inventory rows.")
    out = io.StringIO(newline="")
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["tcgplayer_id", "quantity", "printing"])
    for (pid, _), (qty, label) in totals.items():
        writer.writerow([pid, qty, label])
    out.seek(0)
    if load_csv(out) != totals:
        raise ValueError("Could not confirm quantities and finishes.")
    products = len({pid for pid, _ in totals})
    summary = dict(inputRows=rows, productLinks=links, products=products, lines=len(totals),
                   mergedRows=rows-len(totals), copies=sum(n for n, _ in totals.values()),
                   inventoryCallsBeforeRetries=(products+99)//100 + int(products > 100),
                   headlineOnly=finish is None, sentRequests=0)
    return out.getvalue(), summary


def publish(content, target):
    # A hard link makes the complete file visible at once and never replaces a file.
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        staged = Path(tmp) / "watchlist.csv"
        with open(staged, "x", encoding="utf-8", newline="",
                  opener=lambda p, flags: os.open(p, flags, 0o600)) as f:
            f.write(content)
        os.link(staged, target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--product", required=True, help="column of TCGplayer product IDs or HTTPS product links")
    copies = parser.add_mutually_exclusive_group(required=True)
    copies.add_argument("--quantity", help="quantity column")
    copies.add_argument("--one-each", action="store_true", help="count each input row once")
    variant = parser.add_mutually_exclusive_group(required=True)
    variant.add_argument("--finish", help="column of exact printing names")
    variant.add_argument("--headline", action="store_true", help="accept the headline printing for every product")
    parser.add_argument("-o", "--output", type=Path, help="new file, omit to check only")
    args = parser.parse_args()
    try:
        with args.file.open(encoding="utf-8-sig", newline="") as source:
            content, summary = convert(source, args.product, args.quantity, args.finish)
        if args.output:
            publish(content, args.output)
    except FileExistsError:
        parser.exit(1, "Destination already exists. Choose a new name.\n")
    except (csv.Error, UnicodeError, OSError):
        parser.exit(1, "Check the UTF-8 CSV, paths, permissions and hard link support.\n")
    except (ImportFailure, ValueError) as exc:
        parser.exit(1, str(exc) + "\n")
    print(json.dumps(dict(summary, written=bool(args.output)), indent=2))


if __name__ == "__main__":
    main()
