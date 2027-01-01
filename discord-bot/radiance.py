"""Daily, on-demand comparisons for the reviewed Radiance variants."""
import asyncio
import datetime as dt
import time

# Signature, Overnumbered, printed number, shared card title.
PAIRS = (
    (724638, 722856, 168, "Ekko, Boy Who Shattered Time"),
    (724656, 722345, 169, "Ziggs, Hexplosives Expert"),
    (724651, 722887, 170, "Mordekaiser, Iron Revenant"),
    (724653, 722323, 171, "Orianna, Lady of Clockwork"),
    (724650, 722312, 172, "K'Sante, Pride of Nazumah"),
    (724654, 723435, 173, "Riven, The Exile"),
    (724655, 722338, 174, "Seraphine, Starry-Eyed Songstress"),
    (724642, 722843, 175, "Evelynn, Agony's Embrace"),
    (724657, 721346, 178, "K'Sante, Courageous"),
    (724664, 721350, 179, "Aphelios, Exalted"),
    (724658, 721352, 180, "Ezreal, Dashing"),
    (724662, 721354, 181, "Yone, Blademaster"),
    (724659, 721356, 182, "Kayn, Unleashed"),
    (724663, 721357, 183, "Sett, Kingpin"),
)
BY_ID = {pid: pair for pair in PAIRS for pid in pair[:2]}
PRODUCTS = ",".join(map(str, BY_ID))
RETRY = "No daily snapshot available. Try again in a minute."


def utc_day():
    return dt.datetime.now(dt.UTC).date()


def split_snapshot(body):
    if not (isinstance(body, dict) and body.get("currency") == "USD"
            and body.get("source") == "tcgcsv_tcgplayer" and body.get("marketOnly") is True
            and body.get("maxAgeDays") == 7):
        raise ValueError("Unexpected quote policy")
    rows = body["data"]
    missing = body["missing"]
    if not isinstance(rows, list) or not isinstance(missing, list):
        raise ValueError("Invalid snapshot")
    ids = [r["tcgplayerProductId"] for r in rows] + missing
    if (any(type(i) is not int for i in ids) or len(ids) != len(BY_ID)
            or set(ids) != BY_ID.keys()):
        raise ValueError("Invalid product coverage")
    return {r["tcgplayerProductId"]: r for r in rows}


def matches(row, pid):
    signature, _, number, name = BY_ID[pid]
    variant = "Signature" if pid == signature else "Overnumbered"
    prefix = "Heartsteel " if number >= 178 else ""
    suffix = "*/167" if pid == signature else "/167"
    return (row.get("game") == "riftbound-league-of-legends-trad"
            and row.get("setCode") == "rad-24819" and row.get("printing") == "Foil"
            and row.get("collectorNumber") == str(number) + suffix
            and row.get("name") == f"{name} ({prefix}{variant})")


class DailyRadiance:
    def __init__(self, fetch, render):
        self.fetch = fetch
        self.render = render
        self.lock = asyncio.Lock()
        self.snapshot_day = None
        self.retry_after = 0
        self.rows = {}

    async def lookup(self, product, key):
        if product not in BY_ID:
            return "Use a supported Radiance ID such as 724662 or 721354."
        async with self.lock:
            today = utc_day()
            if self.snapshot_day != today:
                if time.monotonic() < self.retry_after:
                    return RETRY
                try:
                    body = await self.fetch(PRODUCTS, key)
                    if utc_day() != today:
                        return RETRY
                    self.rows = split_snapshot(body)
                except (KeyError, TypeError, ValueError):
                    self.retry_after = time.monotonic() + 60
                    return RETRY
                self.snapshot_day = today
            lines = [f"Riftbound Radiance · checked {today} UTC"]
            for pid in BY_ID[product][:2]:
                row = self.rows.get(pid)
                line = f"#{pid} · No verified quote for this printing."
                if row and matches(row, pid):
                    try:
                        message = self.render(dict(currency="USD", source="tcgcsv_tcgplayer",
                                                   marketOnly=True, maxAgeDays=7,
                                                   missing=[], data=[row]), pid, today)
                        if " USD** market · " in message:
                            line = row["collectorNumber"].replace("*", "\\*") + " · " + message
                    except (ValueError, TypeError, KeyError, OverflowError):
                        pass
                lines.append(line)
            return "\n\n".join(lines)
