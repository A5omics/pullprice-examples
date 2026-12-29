"""Look up a collector number in one public PullPrice set. No API key needed."""
import argparse
import csv
from datetime import date, datetime, timezone
import http.client
import io
import json
import re

SETS = {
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
    conn = http.client.HTTPSConnection(HOST, timeout=15)
    try:
        conn.request("GET", f"/prices/{edition}.csv", headers={
            "Accept": "text/csv", "User-Agent": "PullPrice-Examples/1.0"})
        response = conn.getresponse()
        if response.status != 200 or response.headers.get_content_type() != "text/csv":
            raise ValueError(f"Cannot read the checklist (HTTP {response.status}).")
        expected = response.length
        data = response.read(LIMIT + 1)
        if (expected is not None and len(data) != expected) or len(data) > LIMIT or not data.endswith(b"\n"):
            raise ValueError("Incomplete or oversized checklist.")
        return data.decode("utf-8-sig")
    finally:
        conn.close()


def lookup(edition, number, *, read=download, today=None):
    """Return every matching product. Never combine treatments or infer a selection."""
    if edition not in SETS or not isinstance(number, str) or number != number.strip() or not re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9./ -]{0,49}", number):
        raise ValueError("Choose a supported set and exact collector number, including leading zeros.")
    today = today or datetime.now(timezone.utc).date()
    rows = csv.reader(io.StringIO(read(edition), newline=""), strict=True)
    if next(rows, None) != HEADER.split(","):
        raise ValueError("Unrecognized checklist.")
    seen, matches = set(), []
    prefix = "https://pull-price.com/cards/" + SETS[edition] + "/"
    for row in rows:
        pid, qty, num, name, finish, price, basis, stamp, url = row
        if (pid in seen or not re.fullmatch("[1-9][0-9]{0,8}", pid) or qty != "1"
                or not name.strip() or not url.startswith(prefix)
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
        if num.casefold() == number.casefold():
            matches.append(dict(tcgplayerProductId=int(pid), name=name, collectorNumber=num,
                                printing=finish or None, status=status, marketUsdCents=cents,
                                asOf=stamp or None, basis=basis or None, card=url,
                                preview=f"https://{HOST}/try?via=github&product={pid}"))
    if not seen:
        raise ValueError("Empty checklist.")
    return dict(source=f"https://{HOST}/prices/{edition}.csv", checkedUTC=today.isoformat(),
                matches=len(matches), products=matches)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("edition", choices=SETS)
    parser.add_argument("number", help="Exact number on the card, for example 199/165")
    args = parser.parse_args()
    try:
        print(json.dumps(lookup(args.edition, args.number), indent=2))
    except (ValueError, OSError, http.client.HTTPException, csv.Error) as exc:
        parser.exit(1, f"Lookup failed. {exc}\n")
