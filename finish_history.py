"""Observed raw USD history by card and exact printing. Python 3.10+, standard library."""
import argparse
import csv
from datetime import datetime, timezone, timedelta
from decimal import Decimal
import json
import sys
from urllib.parse import urlencode

import finish_prices as finishes
import pullprice as api


def selection(stream):
    rows = finishes.load(stream)
    unique = {}
    for uid, pid, label, quantity in rows:
        key = uid, pid, finishes.normalized(label)
        if key not in unique:
            unique[key] = [uid, pid, label, 0]
        unique[key][3] += quantity
    if len(unique) > 20:
        raise ValueError("Split the file into groups of at most 20 distinct finishes.")
    return list(unique.values())


def validate(reply, game, printing, days, today):
    failure = api.PullPriceError("Unexpected printing history. No partial result returned.")
    if (not isinstance(reply, dict) or reply.get("game") != game or reply.get("printing") != printing
            or reply.get("lane") != "raw" or type(reply.get("days")) is not int or reply["days"] != days
            or not isinstance(reply.get("data"), list)):
        raise failure
    first = (today - timedelta(days=days - 1)).isoformat()
    previous = None
    result = []
    for point in reply["data"]:
        day = point.get("date") if isinstance(point, dict) else None
        if (not api._day(day) or not first <= day <= today.isoformat() or (previous and day >= previous)
                or point.get("observed") is not True or point.get("source") != "tcgcsv_tcgplayer"
                or point.get("lane") != "raw" or "avg" not in point):
            raise failure
        value = point["avg"]
        if value is not None and (type(value) not in (int, Decimal)
                                  or not Decimal(value).is_finite() or value <= 0):
            raise failure
        result.append({"date": day, "averageUsd": None if value is None else str(value)})
        previous = day
    return result[::-1]


def history(rows, days):
    if type(days) is not int or not 1 <= days <= 3650:
        raise ValueError("Request 1 to 3650 days.")
    key = api._token(None)
    account = api._request("/v1/me", key)
    try:
        cap = account["plan"]["historyDays"]
        remaining = account["usage"]["remaining"]
    except (KeyError, TypeError):
        raise api.PullPriceError("Cannot check plan limits.") from None
    if (cap is not None and (type(cap) is not int or cap < 1)) or type(remaining) is not int:
        raise api.PullPriceError("Cannot check plan limits.")
    if cap is not None and days > cap:
        raise ValueError(f"Your history window is {cap} days. Retry with --days {cap} or less.")
    if remaining < 1 + len(rows):
        raise ValueError("Not enough monthly requests for all finishes. Try a smaller file.")
    cards = finishes.cards_for(rows)
    results = []
    with api._batch_reader(len(rows) > 1) as read:
        for uid, pid, label, quantity in rows:
            card = cards[uid]
            row = dict(cardId=uid, tcgplayerProductId=pid, requested=label, quantity=quantity, points=[])
            results.append(row)
            if card is None:
                row["status"] = "missing_card"
                continue
            if type(card.get("tcgplayerProductId")) is not int or card["tcgplayerProductId"] != pid:
                row["status"] = "product_mismatch"
                continue
            candidates = [p["printing"] for p in card["prices"]
                          if finishes.normalized(p["printing"]) == finishes.normalized(label)]
            if len(candidates) != 1:
                row["status"] = "ambiguous_finish" if candidates else "missing_finish"
                row["available"] = [p["printing"] for p in card["prices"]]
                continue
            game = card.get("game")
            if not isinstance(game, str) or not game:
                raise api.PullPriceError("Missing card game.")
            printing = candidates[0]
            query = urlencode(dict(printing=printing, days=days, observed_only="true"))
            reply = read(f"/v1/cards/{uid}/history?{query}", key)
            points = validate(reply, game, printing, days, datetime.now(timezone.utc).date())
            status = "history" if any(p["averageUsd"] is not None for p in points) else "no_average"
            row.update(status=status if points else "no_observations", game=game, name=card["name"],
                       printing=printing, points=points)
    return dict(source="tcgcsv_tcgplayer", days=days, observedOnly=True, series=results)


def paired(report):
    from compare_history import align
    rows = report["series"]
    if len(rows) != 2 or rows[0]["cardId"] != rows[1]["cardId"] or any("printing" not in r for r in rows):
        raise ValueError("Confirm both printing names for the same card before comparing.")
    series = [{p["date"]: Decimal(p["averageUsd"]) for p in r["points"] if p["averageUsd"] is not None}
              for r in rows]
    result = align([{"productId": r["tcgplayerProductId"]} for r in rows], series)
    return dict(result, cardId=rows[0]["cardId"], name=rows[0]["name"], game=rows[0]["game"],
                printings=[r["printing"] for r in rows], source=report["source"], days=report["days"])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("csv_file")
    cli.add_argument("--days", type=int, default=30)
    cli.add_argument("--compare", action="store_true", help="Compare two finishes of one card on shared dates")
    cli.add_argument("--check", action="store_true", help="Check inputs offline and show the request budget")
    args = cli.parse_args()
    if not 1 <= args.days <= 3650:
        cli.error("Request 1 to 3650 days.")
    try:
        with open(args.csv_file, encoding="utf-8-sig", newline="") as stream:
            rows = selection(stream)
        if args.compare and (len(rows) != 2 or rows[0][0] != rows[1][0]):
            cli.error("Supply two different finishes of the same card.")
        report = (dict(distinctFinishes=len(rows), callsBeforeRetries=2+len(rows), days=args.days)
                  if args.check else history(rows, args.days))
        if args.compare and not args.check:
            report = paired(report)
        print(json.dumps(report, indent=2, allow_nan=False))
    except (api.PullPriceError, csv.Error, ValueError, OSError) as exc:
        sys.exit(str(exc))


if __name__ == "__main__":
    main()
