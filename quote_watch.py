"""Refresh up to 100 confirmed headline printings in one conditional request."""
from datetime import datetime, timezone
from decimal import Decimal
import json
import re

import pullprice as api


def today():
    return datetime.now(timezone.utc).date()


class QuoteWatch:
    """Use one instance per watchlist and account, with sequential refreshes."""

    def __init__(self, selections, *, max_age_days=7):
        if type(max_age_days) is not int or not 0 <= max_age_days <= 7:
            raise ValueError("Choose a maximum age of 0 through 7 UTC days.")
        self._cards = {}
        seen = set()
        for product, card, printing in selections:
            if (type(product) is not int or not 1 <= product < 10**9
                    or product in self._cards or len(self._cards) >= 100
                    or not isinstance(card, str) or not re.fullmatch(
                        r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", card)
                    or card in seen or not isinstance(printing, str) or not printing.strip()
                    or printing.strip() != printing or not printing.isprintable() or len(printing) > 80):
                raise ValueError("Use distinct product IDs, card UUIDs and confirmed finish labels.")
            seen.add(card)
            self._cards[product] = card, printing
        if not self._cards:
            raise ValueError("Select 1 to 100 cards.")
        self._age = max_age_days
        ids = ",".join(map(str, self._cards))
        self._path = f"/v1/quotes?tcgplayer_ids={ids}&max_age_days={max_age_days}&market_only=true"
        self._tag = self._body = self._prior = None

    def refresh(self, *, key=None):
        """Return fresh rows, changes since the last success and transfer status."""
        start = today()
        body, tag = api._request(self._path, api._token(key), raw=True, validator=self._tag)
        unchanged = body is None
        if unchanged:
            if not self._tag or tag != self._tag:
                raise api.PullPriceError("No matching response to reuse.")
            body = self._body
        try:
            batch = json.loads(body, parse_float=Decimal)
        except (ValueError, TypeError):
            raise api.PullPriceError("Invalid quotes JSON.") from None
        if not isinstance(batch, dict) or batch.get("source") != "tcgcsv_tcgplayer" or today() != start:
            raise api.PullPriceError("Cannot confirm quote source or UTC date.")
        rows = api._check(batch, list(self._cards), True, self._age, start)
        data, current = [], {}
        for row in rows:
            pid = row["tcgplayerProductId"]
            uid, printing = self._cards[pid]
            status = row["status"]
            if status != "unknown_product":
                if row.get("id") != uid:
                    status = "card_mismatch"
                elif row.get("printing") != printing and (row.get("printing") or status == "quoted"):
                    status = "printing_mismatch"
            price = row["price"] if status == "quoted" else None
            if price is not None and (not price.is_finite() or price != price.quantize(Decimal("0.01"))):
                raise api.PullPriceError("Invalid market price.")
            old = self._prior.get(pid) if self._prior is not None else None
            current[pid] = status, price
            change = None
            if old and old[1] is not None and price is not None:
                change = price - old[1]
            data.append(dict(tcgplayerProductId=pid, cardId=uid, printing=printing,
                             status=status, previousStatus=old[0] if old else None,
                             price=price, asOf=row.get("asOf") if price is not None else None,
                             change=change))
        # Only remember a complete, validated response. Returned rows are independent.
        self._prior = current
        self._tag = tag if tag and re.fullmatch(r'W/"[A-Za-z0-9+/]{43}="', tag) else None
        self._body = body if self._tag else None
        return dict(currency="USD", source=batch["source"], unchanged=unchanged,
                    priced=sum(r["price"] is not None for r in data), data=data)


if __name__ == "__main__":
    # Two cards with the same set and collector number, but different finishes.
    watch = QuoteWatch([
        (551458, "68c81f5d-d6ae-465b-930a-6d7f7bc9baf2", "Normal"),
        (543928, "0c55c913-ca8e-4f1a-a552-fc1a89059cb0", "Cold Foil"),
    ])
    try:
        for _ in range(2):
            print(json.dumps(watch.refresh(), default=str))
    except (api.PullPriceError, ValueError) as exc:
        raise SystemExit(str(exc)) from None
