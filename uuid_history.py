"""Batch ungraded headline history by PullPrice card UUID. Python 3.10+."""
import argparse
from datetime import datetime, timezone, timedelta
from decimal import Decimal
import json
import re
import sys

import pullprice as api


_UUID = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}")
_GAME = re.compile(r"[a-z0-9][a-z0-9-]{0,63}")


def _items(cards):
    if not isinstance(cards, (list, tuple)):
        raise ValueError("Supply a list of UUIDs or inventory rows.")
    result = {}
    for item in cards:
        if isinstance(item, str):
            uid, game, finish = item, None, None
        elif isinstance(item, dict):
            uid, game, finish = item.get("cardId"), item.get("game"), item.get("printing")
            if (not isinstance(game, str) or not _GAME.fullmatch(game)
                    or not isinstance(finish, str) or not finish.strip() or finish != finish.strip()):
                raise ValueError("Inventory rows need a game and an exact printing.")
        else:
            raise ValueError("Expected a UUID or inventory row.")
        if not isinstance(uid, str) or not uid.isascii() or not _UUID.fullmatch(uid.lower()):
            raise ValueError("Use PullPrice card UUIDs.")
        uid = uid.lower()
        if uid in result and result[uid] != (game, finish):
            raise ValueError("Conflicting game or printing for the same UUID.")
        result[uid] = game, finish
    return result


def _plan(count, token, days):
    if count <= 2:
        return 2, days
    try:
        me = api._request("/v1/me", token)
        size = me["plan"]["historyBatchSize"]
        cap = me["plan"]["historyDays"]
        left = me["usage"]["remaining"]
    except (KeyError, TypeError):
        raise api.PullPriceError("Cannot verify batch limits.") from None
    if (type(size) is not int or not 1 <= size <= 50 or type(left) is not int or left < 0
            or (cap is not None and (type(cap) is not int or cap < 1))):
        raise api.PullPriceError("Cannot verify batch limits.")
    if (count + size - 1) // size > left:
        raise api.PullPriceError("Insufficient quota for the complete history request.")
    return size, min(days, cap or 90)


def _read(batch, group, expected, days, since, observed_only):
    error = api.PullPriceError("Invalid UUID history response. No partial results returned.")
    if (not isinstance(batch, dict) or batch.get("currency") != "USD" or batch.get("lane") != "raw"
            or batch.get("source") != "tcgcsv_tcgplayer" or type(batch.get("days")) is not int
            or batch["days"] not in (days, min(days, 30))
            or not isinstance(batch.get("data"), list) or not isinstance(batch.get("missing"), list)):
        raise error
    def amount(value):
        if value is None:
            return None
        if type(value) not in (int, Decimal) or not Decimal(value).is_finite() or value <= 0:
            raise error
        return Decimal(value)

    rows = {}
    today = datetime.now(timezone.utc).date()
    # Between UTC midnight and the next publication, a full window can end yesterday.
    earliest = (today - timedelta(days=batch["days"])).isoformat()
    today = today.isoformat()
    for row in batch["data"]:
        uid = row.get("id") if isinstance(row, dict) else None
        if uid not in group or uid in rows or not isinstance(row.get("history"), list):
            raise error
        game, finish = row.get("game"), row.get("printing")
        if (not isinstance(game, str) or not _GAME.fullmatch(game) or "printing" not in row
                or (finish is not None and (not isinstance(finish, str) or not finish.strip()))):
            raise error
        if len(row["history"]) > batch["days"]:
            raise error
        wanted_game, wanted_finish = expected[uid]
        points = []
        previous = None
        for point in row["history"]:
            day = point.get("date") if isinstance(point, dict) else None
            if (not api._day(day) or not earliest <= day <= today or (previous and day >= previous)
                    or (since and day < since) or type(point.get("observed")) is not bool
                    or (observed_only and not point["observed"]) or "avg" not in point or "min" not in point):
                raise error
            points.append(dict(date=day, avg=amount(point["avg"]), min=amount(point["min"]),
                               observed=point["observed"]))
            previous = day
        status = ("game_mismatch" if wanted_game and game != wanted_game else
                  "printing_mismatch" if wanted_finish and finish != wanted_finish else
                  "empty" if not points else "ok")
        rows[uid] = dict(cardId=uid, game=game, printing=finish, status=status,
                         points=points[::-1] if status == "ok" else [])
    for uid in batch["missing"]:
        if uid not in group or uid in rows:
            raise error
        rows[uid] = dict(cardId=uid, game=None, printing=None, status="missing", points=[])
    if len(rows) != len(group):
        raise error
    return [rows[uid] for uid in group]


def history(cards, *, days=30, since=None, observed_only=False, key=None):
    """Return one USD series per distinct UUID in input order, oldest point first."""
    if (type(days) is not int or not 1 <= days <= 90 or type(observed_only) is not bool
            or (since is not None and not api._day(since))):
        raise ValueError("Use 1–90 days, an optional YYYY-MM-DD date and a boolean observed_only.")
    expected = _items(cards)
    ids = list(expected)
    if not ids:
        return []
    token = api._token(key)
    size, window = _plan(len(ids), token, days)
    suffix = f"&days={window}" + ("&since=" + since if since else "")
    if observed_only:
        suffix += "&observed_only=true"
    result = []
    actual = None
    for start in range(0, len(ids), size):
        group = ids[start:start + size]
        batch = api._request("/v1/history?ids=" + ",".join(group) + suffix, token)
        rows = _read(batch, group, expected, window, since, observed_only)
        if actual is not None and actual != batch["days"]:
            raise api.PullPriceError("Window changed between batches. Retry the full request.")
        actual = batch["days"]
        for row in rows:
            row.update(currency="USD", requestedDays=days, days=actual, windowLimited=actual < days)
        result.extend(rows)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--ids", nargs="+", metavar="UUID")
    source.add_argument("--inventory", metavar="FILE")
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--since")
    parser.add_argument("--observed-only", action="store_true")
    args = parser.parse_args()
    try:
        cards = args.ids
        if args.inventory:
            with open(args.inventory, encoding="utf-8") as file:
                cards = json.load(file)
            if not isinstance(cards, list) or not cards or not all(isinstance(c, dict) for c in cards):
                raise ValueError()
        output = history(cards, days=args.days, since=args.since, observed_only=args.observed_only)
        print(json.dumps(output, default=str, indent=2))
    except (ValueError, OSError, api.PullPriceError) as exc:
        print(str(exc) if isinstance(exc, api.PullPriceError) else "Check the UUIDs, inventory, dates and PULLPRICE_KEY.",
              file=sys.stderr)
        sys.exit(1)
