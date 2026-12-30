"""Search by name, then confirm a PullPrice card ID for a quote or chart."""
import argparse
import json
import re
from urllib.parse import quote, urlencode

import pullprice as api

FIELDS = "game,gameName,set,name,collectorNumber,rarity,url,tcgplayerProductId"
CODE = r"[a-zA-Z0-9][a-zA-Z0-9-]{0,63}"
UUID = r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}"


def valid_number(number):
    """Allow literal catalog punctuation, never URLs, credentials or controls."""
    return (isinstance(number, str) and number.strip() == number
            and bool(re.fullmatch(r"[A-Za-z0-9 ./+*()\[\]|_:-]{1,50}", number))
            and bool(re.search(r"[A-Za-z0-9]", number))
            and not re.search(r"pp_(live|test)_|bearer |://|www\.|\S//\S", number, re.I))


def valid_title(name):
    """Accept printed punctuation. Keep links, emails and credentials out of requests."""
    if not isinstance(name, str) or not 1 <= len(name) <= 300 or name.strip() != name or not name.isprintable():
        return False
    if name in ("_____", "______") or name.lower() == r"mm:\copy":
        return True
    return (any(c.isalnum() for c in name)
            and not re.search(r"\\|://|^//|^.{0,2}//.{0,2}$|www\.|pp_(?:live|test)_|"
                              r"\bbearer\s+[a-z0-9._~+/-]{10,}|^bearer\s+[a-z0-9._~+/-]+$|"
                              r"@(?!(?:ignister|gic|r\b|tell1te|ze|ster))|@[^ ]*\.", name, re.I))


def search(name, game, *, set_code=None, number=None, page=1, key=None, exact_title=None, exact=False):
    """Fetch one page of candidates, preserving separate cards with a shared product."""
    if type(exact) is not bool or (exact and exact_title is not None):
        raise ValueError("Choose either exact search or a local title filter.")
    if exact:
        if not valid_title(name):
            raise ValueError("Use a full catalog title of 1–300 characters. Preserve punctuation and spacing.")
    elif (not isinstance(name, str) or not 3 <= len(name) <= 80 or name.strip() != name
            or not name.isprintable() or not 1 <= len(name.split()) <= 6
            or not any(c.isalnum() for c in name) or any(x in name.lower() for x in
                ("//", "www.", "@", "pp_live_", "pp_test_", "bearer "))):
        raise ValueError("Use a card name of 3–80 characters and up to six words.")
    for code in [game] + ([] if set_code is None else [set_code]):
        if not isinstance(code, str) or not re.fullmatch(CODE, code):
            raise ValueError("Use the game and set codes from PullPrice.")
    if type(page) is not int or not 1 <= page <= 20:
        raise ValueError("Use a page from 1 to 20.")
    if number is not None and not valid_number(number):
        raise ValueError("Provide the collector number as text, keeping leading zeros.")
    if exact_title is not None and (not isinstance(exact_title, str)
            or not 1 <= len(exact_title) <= 300 or not exact_title.isprintable()
            or not exact_title.strip()):
        raise ValueError("Use the full printed catalog title.")
    params = dict(game=game, limit=5, page=page, fields=FIELDS)
    params["exact_name" if exact else "q"] = name
    if set_code is not None:
        params["set"] = set_code
    if number is not None:
        params["collector_number"] = number
    token = api._token(key)
    if any(token in str(v) for v in params.values()):
        raise ValueError("Keep credentials out of search fields.")
    result = api._request("/v1/search?" + urlencode(params), token)
    error = api.PullPriceError("Unexpected search response. No selection made.")
    if not isinstance(result, dict):
        raise error
    rows, total = result.get("data"), result.get("total")
    if (result.get("page") != page or result.get("limit") != 5
            or type(total) is not int or total < 0 or not isinstance(rows, list)
            or len(rows) != max(0, min(5, total - (page - 1) * 5))):
        raise error
    seen = set()
    cards = []
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("set"), dict):
            raise error
        uid, code = row.get("id"), row["set"].get("code")
        pid, num, url = row.get("tcgplayerProductId"), row.get("collectorNumber"), row.get("url")
        if (not isinstance(uid, str) or not re.fullmatch(UUID, uid) or uid in seen
                or row.get("game") != game or not isinstance(code, str) or not code
                or not all(isinstance(v, str) and v for v in (row.get("name"), row["set"].get("name")))
                or (exact and row["name"].lower() != name.lower())
                or (set_code is not None and code != set_code)
                or (num is not None and not isinstance(num, str))
                or (number is not None and (num or "").casefold() != number.casefold())
                or (pid is not None and (type(pid) is not int or not 0 < pid < 10**9))):
            raise error
        prefix = f"https://pull-price.com/cards/{game}/{quote(code, safe='')}/"
        if url is not None and (not isinstance(url, str) or not url.startswith(prefix)
                                or not re.fullmatch(r"[a-zA-Z0-9_-]+", url[len(prefix):])):
            raise error
        seen.add(uid)
        cards.append(dict(id=uid, game=game, name=row["name"], setCode=code,
                          setName=row["set"]["name"], collectorNumber=num, rarity=row.get("rarity"),
                          tcgplayerProductId=pid, url=url))
    next_page = page + 1 if page < 20 and 5 * page < total else None
    if exact_title is not None:
        return dict(candidateTotal=total, page=page, nextPage=next_page,
                    moreCandidates=5 * page < total,
                    data=[c for c in cards if c["name"] == exact_title])
    return dict(total=total, page=page, nextPage=next_page, data=cards)


def lookup(name, game, *, card_id=None, days=None, key=None, **filters):
    """Recheck a selection on the same page before requesting its USD data."""
    if days is not None and (not card_id or type(days) is not int or days not in (30, 90)):
        raise ValueError("For history select a listed card ID and 30 or 90 days.")
    if card_id is not None and (not isinstance(card_id, str) or not re.fullmatch(UUID, card_id)):
        raise ValueError("Use a PullPrice card ID from search results.")
    page = search(name, game, key=key, **filters)
    if card_id is None:
        return page
    card = next((c for c in page["data"] if c["id"] == card_id), None)
    if not card or not card["tcgplayerProductId"]:
        raise ValueError("Select a card on this page with a TCGplayer product ID.")
    pid = card["tcgplayerProductId"]
    if days:
        path = f"/v1/history?tcgplayer_ids={pid}&days={days}&observed_only=true"
        reply = api._request(path, api._token(key))
        row, = api._history_rows(reply, [pid], days, None, True)
        if row["status"] == "unknown_product":
            return dict(card=card, status="unknown_product", points=[])
        raw = reply["data"][0]
        if row["cardId"] != card_id or row["game"] != game or raw.get("setName") != card["setName"]:
            return dict(card=card, status="printing_mismatch", points=[])
        return dict(card=card, requestedDays=days, days=reply["days"], printing=row["printing"],
                    currency="USD", status="observed" if row["points"] else "no_observations",
                    points=row["points"])
    row, = api.get_quotes([pid], key=key)
    if row["status"] == "unknown_product":
        return dict(card=card, status="unknown_product", price=None)
    if any(row.get(field) != card[field] for field in ("id", "game", "setCode", "collectorNumber")):
        return dict(card=card, status="printing_mismatch", price=None)
    if row["status"] != "quoted":
        return dict(card=card, status=row["status"], price=None)
    return dict(card=card, status="quoted", currency="USD", price=row["price"],
                asOf=row["asOf"], printing=row.get("printing"), basis=row["basis"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("name")
    parser.add_argument("--game", required=True)
    parser.add_argument("--set", dest="set_code")
    parser.add_argument("--number")
    titles = parser.add_mutually_exclusive_group()
    titles.add_argument("--exact", action="store_true", help="Match the complete name before pagination, ignoring case.")
    titles.add_argument("--exact-title", help="Keep only this exact catalog title on the requested page.")
    parser.add_argument("--page", type=int, default=1)
    parser.add_argument("--id", dest="card_id")
    parser.add_argument("--days", type=int, choices=[30, 90])
    try:
        print(json.dumps(lookup(**vars(parser.parse_args())), default=str, indent=2))
    except (ValueError, api.PullPriceError) as exc:
        parser.exit(1, f"{exc}\n")
