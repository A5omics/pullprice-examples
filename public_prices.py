"""Look up a product by number, name or TCGplayer ID in one public PullPrice set. No API key needed."""
import argparse
import csv
from datetime import date, datetime, timezone
import http.client
import io
import json
import os
import re
import unicodedata
import zlib

SETS = {
    "pokemon-prize-pack-series": "pokemon/prize-pack-series-cards-22880",
    "pokemon-151": "pokemon/mew-23237",
    "pokemon-scarlet-violet": "pokemon/svi-22873",
    "mtg-final-fantasy": "magic/fin-24219",
    "mtg-foundations": "magic/fdn-23556",
    "fab-part-the-mistveil": "flesh-blood-tcg/mst-23476",
    "fab-welcome-to-rathe": "flesh-blood-tcg/wtr-2726",
}
HOST = "api.pull-price.com"
HEADER = "tcgplayer_id,quantity,collector_number,name,printing,price_usd,basis,as_of,card_url"
LIMIT = 2_000_000


def download(edition):
    if edition not in SETS:
        raise ValueError("Unknown set.")
    # Keep automated verification separate from ordinary checklist usage.
    agent = ("PullPrice/1.0 (synthetic check)" if os.getenv("PULLPRICE_SYNTHETIC_CHECK") == "1"
             else "PullPrice-Examples/1.0")
    conn = http.client.HTTPSConnection(HOST, timeout=15)
    try:
        conn.request("GET", f"/prices/{edition}.csv", headers={
            "Accept": "text/csv", "Accept-Encoding": "gzip", "User-Agent": agent})
        response = conn.getresponse()
        if response.status != 200 or response.headers.get_content_type() != "text/csv":
            raise ValueError(f"Cannot read the checklist (HTTP {response.status}).")
        expected = response.length
        data = response.read(LIMIT + 1)
        if (expected is not None and len(data) != expected) or len(data) > LIMIT:
            raise ValueError("Incomplete or oversized checklist.")
        encoding = response.getheader("Content-Encoding", "identity").strip().lower()
        if encoding == "gzip":
            # Bound the expanded body too. Reject a truncated trailer or any extra member.
            decoder = zlib.decompressobj(16 + zlib.MAX_WBITS)
            try:
                data = decoder.decompress(data, LIMIT + 1)
            except zlib.error as error:
                raise ValueError("Invalid compressed checklist.") from error
            if not decoder.eof or decoder.unused_data or decoder.unconsumed_tail:
                raise ValueError("Incomplete or oversized compressed checklist.")
        elif encoding != "identity":
            raise ValueError("Unsupported checklist encoding.")
        if len(data) > LIMIT or not data.endswith(b"\n"):
            raise ValueError("Incomplete or oversized checklist.")
        return data.decode("utf-8-sig")
    finally:
        conn.close()


def normalized_title(value):
    # Match the offline directory's punctuation and accent handling.
    chars = (c for c in unicodedata.normalize("NFKD", value).lower()
             if not unicodedata.category(c).startswith("M") and c not in "’'")
    return " ".join("".join(c if c.isalnum() else " " for c in chars).split())


def lookup(edition, number=None, *, name=None, product=None, products=None, read=download, today=None):
    """Return every matching product. Never combine treatments or infer a selection."""
    if edition not in SETS or sum(x is not None for x in (number, name, product, products)) != 1:
        raise ValueError("Choose a supported set and exactly one of number, name, product ID or product list.")
    if number is not None and (not isinstance(number, str) or number != number.strip()
                               or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9./ -]{0,49}", number)):
        raise ValueError("Use the exact collector number, including leading zeros.")
    if name is not None and (not isinstance(name, str) or not name.isprintable()
                             or not 3 <= len(name.strip()) <= 160):
        raise ValueError("Use at least three characters of the card name.")
    if product is not None and (type(product) is not int or not 1 <= product <= 999999999):
        raise ValueError("Use a numeric TCGplayer product ID.")
    ids = None
    if products is not None:
        if (not isinstance(products, (list, tuple)) or not 1 <= len(products) <= 10
                or any(type(i) is not int or not 1 <= i <= 999999999 for i in products)
                or len(set(products)) != len(products)):
            raise ValueError("Use 1 to 10 distinct product IDs.")
        ids = set(products)
    term = name.strip().casefold() if name is not None else None
    # Keep literal matches, including short punctuation-heavy titles. Only
    # broaden a name when at least three letters or digits remain.
    folded = normalized_title(name) if name is not None else ""
    if len(folded.replace(" ", "")) < 3:
        folded = ""
    printed = None
    if name is not None and "#" in name:
        label, _, suffix = name.partition("#")
        term, printed = normalized_title(label), suffix.strip().lower()
        if len(term.replace(" ", "")) < 3 or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9./ -]{0,49}", suffix.strip()):
            raise ValueError("Use a name followed by # and the exact collector number.")
    today = today or datetime.now(timezone.utc).date()
    rows = csv.reader(io.StringIO(read(edition), newline=""), strict=True)
    if next(rows, None) != HEADER.split(","):
        raise ValueError("Unrecognized checklist.")
    seen, matches = set(), []
    prefix = "https://pull-price.com/cards/" + SETS[edition] + "/"
    for row in rows:
        pid, qty, num, title, finish, price, basis, stamp, url = row
        if (pid in seen or not re.fullmatch("[1-9][0-9]{0,8}", pid) or qty != "1"
                or not title.strip() or not url.startswith(prefix)
                or not re.fullmatch("[a-zA-Z0-9_-]+", url[len(prefix):])):
            raise ValueError("Inconsistent product identity.")
        seen.add(pid)
        cents = None
        status = "missing"
        if price or basis or stamp:
            if (not re.fullmatch(r"[0-9]+\.[0-9]{2}", price)
                    or basis not in ("market", "low_ask", "mid_ask", "unspecified")
                    or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", stamp)):
                raise ValueError("Unexpected price fields.")
            age = (today - date.fromisoformat(stamp)).days
            value = int(price.replace(".", ""))
            if age < 0 or value <= 0:
                raise ValueError("Invalid price or date.")
            if basis != "market":
                status = "not_market"
            elif age > 7:
                status = "too_old"
            elif not finish.strip():
                status = "unknown_finish"
            else:
                status, cents = "quoted", value
        if ((number is not None and num.casefold() == number.casefold())
                or (printed is not None and num.lower() == printed and term in normalized_title(title))
                or (printed is None and term is not None
                    and (term in title.casefold() or (folded and folded in normalized_title(title))))
                or product == int(pid) or (ids is not None and int(pid) in ids)):
            matches.append(dict(tcgplayerProductId=int(pid), name=title, collectorNumber=num,
                                printing=finish or None, status=status, marketUsdCents=cents,
                                asOf=stamp or None, basis=basis or None, card=url,
                                preview=f"https://{HOST}/try?via=github&product={pid}"))
    if not seen:
        raise ValueError("Empty checklist.")
    # Finish validating the entire checklist before exposing any price.
    if ids is not None:
        index = {item["tcgplayerProductId"]: item for item in matches}
        matches = [index[i] for i in products if i in index]
    result = dict(source=f"https://{HOST}/prices/{edition}.csv", checkedUTC=today.isoformat(),
                  matches=len(matches), products=matches)
    if ids is not None:
        result["missingProductIds"] = [i for i in products if i not in index]
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("edition", choices=SETS)
    parser.add_argument("--name", help="Part of the name, optionally followed by # and the exact number, e.g. Cloud #10")
    parser.add_argument("--product", type=int, help="Exact TCGplayer product ID")
    parser.add_argument("--products", nargs="+", type=int, help="Up to ten distinct TCGplayer IDs in one set")
    parser.add_argument("number", nargs="?", help="Exact number on the card, for example 199/165")
    args = parser.parse_args()
    try:
        print(json.dumps(lookup(args.edition, args.number, name=args.name, product=args.product,
                                products=args.products), indent=2))
    except (ValueError, OSError, http.client.HTTPException, csv.Error) as exc:
        parser.exit(1, f"Lookup failed. {exc}\n")
