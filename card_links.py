"""Resolve one or two public PullPrice card links. Python 3.10+. Market and history requests need a key."""
import argparse
from html.parser import HTMLParser
from http.client import HTTPSConnection
import json
import os
import re
import sys
import zlib

HOST = "pull-price.com"
LIMIT = 1024 * 1024
PAGE = re.compile(r"https://pull-price\.com(/cards/([a-z0-9][a-z0-9-]{0,63})/([A-Za-z0-9_-]{1,64})/[A-Za-z0-9_-]{1,300})/?")


def _path(link):
    if not isinstance(link, str) or len(link) > 2048 or not link.isprintable() or "\\" in link:
        raise ValueError("Invalid link.")
    match = PAGE.fullmatch(re.split(r"[?#]", link.strip(), maxsplit=1)[0])
    if not match:
        raise ValueError("Expected an HTTPS PullPrice card page.")
    return match.groups()


def _download(path):
    # The public lookup never reads PULLPRICE_KEY or sends the supplied query.
    conn = HTTPSConnection(HOST, timeout=12)
    try:
        conn.request("GET", path, headers={"Accept": "text/html", "Accept-Encoding": "gzip",
                                           "User-Agent": "PullPrice-Card-Link/1.0"})
        response = conn.getresponse()
        if response.status != 200 or response.headers.get_content_type() != "text/html":
            raise ValueError("Expected a card page without redirects.")
        size = response.length
        raw = response.read(LIMIT + 1)
        if len(raw) > LIMIT or (size is not None and len(raw) != size):
            raise ValueError("Incomplete or oversized card page.")
        encoding = response.getheader("Content-Encoding", "identity").strip().lower()
        if encoding == "gzip":
            # Require one complete member. Bound the decoded page before parsing metadata.
            decoder = zlib.decompressobj(16 + zlib.MAX_WBITS)
            try:
                raw = decoder.decompress(raw, LIMIT + 1)
            except zlib.error as error:
                raise ValueError("Invalid compressed card page.") from error
            if len(raw) > LIMIT or not decoder.eof or decoder.unused_data or decoder.unconsumed_tail:
                raise ValueError("Incomplete or oversized compressed card page.")
        elif encoding != "identity":
            raise ValueError("Unsupported card page encoding.")
        return raw.decode("utf-8")
    finally:
        conn.close()


def _unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Ambiguous metadata.")
    return obj


class _Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.products = []
        self.script = None

    def handle_starttag(self, tag, attrs):
        if tag not in ("link", "script"):
            return
        a = _unique(attrs)
        if tag == "link" and "canonical" in (a.get("rel") or "").lower().split():
            self.links.append(a.get("href"))
        if tag == "script" and a.get("type") == "application/ld+json":
            self.script = []

    def handle_data(self, text):
        if self.script is not None:
            self.script.append(text)

    def handle_endtag(self, tag):
        if tag == "script" and self.script is not None:
            doc = json.loads("".join(self.script), object_pairs_hook=_unique)
            self.script = None
            if isinstance(doc, dict) and doc.get("@type") == "Product":
                self.products.append(doc)


def _text(value):
    if not isinstance(value, str) or not value or value.strip() != value or not value.isprintable():
        raise ValueError("Missing or invalid card attribute.")
    return value


def _field(items, label, optional=False):
    if not isinstance(items, list) or not all(isinstance(i, dict) for i in items):
        raise ValueError("Invalid product metadata.")
    fields = [i for i in items if i.get("name") == label]
    if optional and not fields:
        return None
    if len(fields) != 1 or fields[0].get("@type") != "PropertyValue":
        raise ValueError("Missing or ambiguous card attribute.")
    return _text(fields[0].get("value"))


def _retail(product, html):
    from datetime import date, datetime, timezone
    props = product["additionalProperty"]
    labels = [_text(p.get("name")) for p in props]
    sections = html.split('<div class="note retail" id="retail">')
    if len(sections) == 1 and not any("retail" in k.lower() for k in labels):
        return None
    if (len(sections) != 2 or "offers" in product or "isRelatedTo" in product or
            any(k.startswith(("Headline", "Archived", "TCGplayer ")) for k in labels)):
        raise ValueError("Conflicting price data.")
    language = _field(props, "Retail printing language")
    stamp = _field(props, "Retail date")
    day = date.fromisoformat(stamp)
    if (day.isoformat() != stamp or day > datetime.now(timezone.utc).date() or
            _field(props, "Retail source") != "MTGJSON" or language not in {
                "Japanese", "Italian", "German", "Russian", "Spanish", "French", "Korean",
                "Portuguese", "Simplified Chinese", "Traditional Chinese"}):
        raise ValueError("Invalid retail reference.")
    block = sections[1].split("</div>", 1)[0]
    if (f"<b>Retail prices · {language}</b>" not in block or
            f'<p>{stamp} · via <a href="https://mtgjson.com/">MTGJSON</a></p>' not in block or
            "excluded from market history" not in block or block.count("<tbody>") != 1):
        raise ValueError("Retail table differs.")
    prices, rows, seen = [], [], set()
    for label in labels:
        if "retail" not in label.lower() or label in {"Retail printing language", "Retail date", "Retail source"}:
            continue
        match = re.fullmatch(r"(Card Kingdom|Mana Pool) (Foil|Nonfoil) retail \(USD\) on " + stamp, label)
        value = _field(props, label)
        if (not match or match.groups() in seen or not re.fullmatch(r"\$(?:0|[1-9][0-9]{0,7})\.[0-9]{2}", value)
                or value == "$0.00"):
            raise ValueError("Unverified store reference.")
        store, finish = match.groups()
        seen.add(match.groups())
        rows.append(f"<tr><td>{store}</td><td>{finish}</td><td>{value}</td></tr>")
        prices.append(dict(store=store, finish=finish, retailUsdCents=int(value[1:].replace(".", ""))))
    if not rows or "<tbody>" + "".join(rows) + "</tbody>" not in block:
        raise ValueError("Retail values differ.")
    return dict(basis="retail", currency="USD", via="MTGJSON", language=language, asOf=stamp, prices=prices)


def _card(parts, read, retail=False):
    path, game, edition = parts
    url = "https://" + HOST + path
    page = _Page()
    html = read(path)
    page.feed(html)
    page.close()
    if page.links != [url] or len(page.products) != 1 or page.script is not None:
        raise ValueError("Cannot verify a unique canonical card.")
    product = page.products[0]
    if product.get("url") != url or product.get("@id") != url + "#card":
        raise ValueError("Product belongs to a different page.")
    uid = _field(product.get("identifier"), "PullPrice card ID")
    pid = _field(product["identifier"], "TCGplayer product ID", True)
    if not re.fullmatch(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}", uid):
        raise ValueError("Invalid card UUID.")
    if pid is not None and not re.fullmatch("[1-9][0-9]{0,8}", pid):
        raise ValueError("Invalid product ID.")
    props = product.get("additionalProperty")
    related = "isRelatedTo" in product
    finish = None if related else _field(props, "Headline printing", True)
    reason = ("related_card" if related else "missing_product" if not pid else
              "missing_printing" if not finish else "identified")
    card = dict(url=url, game=game, setCode=edition, setName=_field(props, "Set"),
                name=_text(product.get("name")), number=_field(props, "Collector number", True),
                printing=finish, productId=int(pid) if pid else None, cardId=uid.lower(), status=reason)
    if retail:
        ref = _retail(product, html)
        if ref and not pid:
            raise ValueError("Missing retail identity.")
        card.update(status="retail_only" if ref else "no_retail_reference", retailReference=ref)
    return card


def resolve(links, *, read=None, retail=False):
    """Return identities in input order. No credentials. Store references require explicit opt-in."""
    if not isinstance(links, (list, tuple)) or not 1 <= len(links) <= 2:
        raise ValueError("Supply one or two links.")
    pages = [_path(link) for link in links]
    if retail and any(page[1] != "magic" for page in pages):
        raise ValueError("Use Magic card pages for retail.")
    if len(set(pages)) != len(pages):
        raise ValueError("Choose distinct pages.")
    if read is None and len(pages) == 2:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=2) as pool:
            cards = list(pool.map(lambda page: _card(page, _download, retail), pages))
    else:
        cards = [_card(page, _download if read is None else read, retail) for page in pages]
    for key in ("cardId", "productId"):
        ids = [card[key] for card in cards if card[key] is not None]
        if len(set(ids)) != len(ids):
            raise ValueError("Duplicate identity. Verify each card separately.")
    return cards


def inventory(cards):
    if not cards or any(c["status"] != "identified" for c in cards):
        raise ValueError("Each card needs its own product ID and a confirmed finish.")
    return [dict(cardId=c["cardId"], productId=c["productId"], game=c["game"],
                 printing=c["printing"], quantity=1) for c in cards]


def preview(cards):
    return "https://api.pull-price.com/try?via=github&product=" + "&compare=".join(
        str(c["productId"]) for c in cards)


def _pin(card):
    # Keep free text, user-supplied URLs and credentials out of shell commands.
    finish = _text(card["printing"]).encode("utf-8")
    if len(finish) > 256:
        raise ValueError("Printing is too long.")
    return f'{card["productId"]}:{card["cardId"]}:{card["game"]}:{finish.hex()}'


def _pinned(tokens):
    if not 1 <= len(tokens) <= 2:
        raise ValueError("Supply one or two selections.")
    cards = []
    for token in tokens:
        if len(token) > 640:
            raise ValueError("Invalid selection.")
        pid, uid, game, encoded = token.split(":")
        if (not re.fullmatch("[1-9][0-9]{0,8}", pid)
                or not re.fullmatch("[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", uid)
                or not re.fullmatch("[a-z0-9][a-z0-9-]{0,63}", game)
                or not re.fullmatch("[0-9a-f]{2,512}", encoded)):
            raise ValueError("Invalid selection.")
        cards.append(dict(productId=int(pid), cardId=uid, game=game, status="identified",
                          printing=_text(bytes.fromhex(encoded).decode("utf-8"))))
    if any(len({c[key] for c in cards}) != len(cards) for key in ("cardId", "productId")):
        raise ValueError("Duplicate selection.")
    return cards


def api_commands(cards):
    items = inventory(cards)
    tokens = [_pin(c) for c in items]
    _pinned(tokens)
    pins = " ".join(tokens)
    return dict(signup=preview(cards) + "#selected-api",
                prices="python3 card_links.py --pinned --prices " + pins,
                history="python3 card_links.py --pinned --history 30 --observed-only " + pins,
                setup="Confirm game, set, number and printing. Set PULLPRICE_KEY locally. "
                      "Each command makes one API request. Use only quoted prices and ok history. "
                      "Daily averages can include listings.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("links", nargs="+")
    parser.add_argument("--pinned", action="store_true", help="Reuse exact selections from quickstart.py")
    parser.add_argument("--observed-only", action="store_true", help="Exclude carried days from history")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--retail", action="store_true", help="Check dated Magic store references without a key")
    mode.add_argument("--prices", action="store_true", help="Request current USD prices with PULLPRICE_KEY")
    mode.add_argument("--history", type=int, choices=range(1, 91), metavar="DAYS",
                      help="Request 1–90 days of USD history with PULLPRICE_KEY")
    mode.add_argument("--save", metavar="NEW_FILE", help="Save all identified printings as inventory JSON")
    args = parser.parse_args()
    if args.pinned and not (args.prices or args.history):
        parser.error("Use --pinned with --prices or --history.")
    if args.observed_only and not args.history:
        parser.error("Use --observed-only with --history.")
    try:
        cards = _pinned(args.links) if args.pinned else resolve(args.links, retail=args.retail)
        result = {"cards": cards}
        if all(c["status"] == "identified" for c in cards):
            result["preview"] = preview(cards)
        if args.save is not None:
            data = json.dumps(inventory(cards), indent=2) + "\n"
            with open(args.save, "x", encoding="utf-8") as file:
                file.write(data)
            result["saved"] = len(cards)
        elif args.prices or args.history:
            items = inventory(cards)
            if not os.getenv("PULLPRICE_KEY"):
                parser.exit(1, "Set PULLPRICE_KEY locally or preview your selection at " +
                            result["preview"] + "#selected-api\n")
            try:
                if args.prices:
                    from uuid_prices import prices
                    result["prices"] = prices(items)
                else:
                    from uuid_history import history
                    result["history"] = history(items, days=args.history, observed_only=args.observed_only)
            except ImportError:
                parser.exit(1, "Keep pullprice.py, uuid_prices.py and uuid_history.py beside card_links.py.\n")
            except Exception:
                parser.exit(1, "No verified result. Check PULLPRICE_KEY, quota and API availability.\n")
        print(json.dumps(result, default=str, indent=2))
    except FileExistsError:
        parser.exit(1, "Choose a new inventory filename. Existing file left unchanged.\n")
    except Exception:
        if args.pinned:
            parser.exit(1, "Check the selections. Copy the complete command from quickstart.py.\n")
        if args.retail:
            parser.exit(1, "Cannot verify dated retail data. Check the Magic links and try again.\n")
        parser.exit(1, "Check the card URLs, printing and output path. Try https://api.pull-price.com/find\n")


if __name__ == "__main__":
    main()
