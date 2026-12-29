"""Import complete PullPrice bulk_export.py directories into a local SQLite database."""
import argparse
from contextlib import closing
from datetime import date
import json
from pathlib import Path
import re
import sqlite3
import sys
from uuid import UUID

from bulk_export import ExportError, checkpoint


SCHEMA = [
    "CREATE TABLE IF NOT EXISTS pullprice_meta (version INTEGER PRIMARY KEY)",
    """CREATE TABLE IF NOT EXISTS cards (
        card_id TEXT PRIMARY KEY NOT NULL, game_code TEXT NOT NULL, set_code TEXT NOT NULL,
        name TEXT NOT NULL, collector_number TEXT, rarity TEXT, image_url TEXT,
        current_price_cents INTEGER, price_date TEXT)""",
    "CREATE INDEX IF NOT EXISTS cards_by_set ON cards(game_code, set_code, collector_number)",
    """CREATE TABLE IF NOT EXISTS prices (
        card_id TEXT NOT NULL, game_code TEXT NOT NULL, printing TEXT, price_lane TEXT NOT NULL,
        source TEXT NOT NULL, price_date TEXT NOT NULL, avg_price TEXT, min_price TEXT)""",
    # NULL is a valid unspecified printing. Keep it distinct from an empty label.
    """CREATE UNIQUE INDEX IF NOT EXISTS observations ON prices(
        card_id, printing IS NULL, coalesce(printing, ''), price_lane, source, price_date)""",
    "CREATE INDEX IF NOT EXISTS card_dates ON prices(card_id, price_date)",
]

UPSERT = {
    "cards": """INSERT INTO cards VALUES (?,?,?,?,?,?,?,?,?)
        ON CONFLICT(card_id) DO UPDATE SET game_code=excluded.game_code,
        set_code=excluded.set_code, name=excluded.name, collector_number=excluded.collector_number,
        rarity=excluded.rarity, image_url=excluded.image_url,
        current_price_cents=excluded.current_price_cents, price_date=excluded.price_date""",
    "prices": """INSERT INTO prices VALUES (?,?,?,?,?,?,?,?)
        ON CONFLICT DO UPDATE SET game_code=excluded.game_code,
        avg_price=excluded.avg_price, min_price=excluded.min_price""",
}


def require(ok):
    if not ok:
        raise ExportError("Invalid or incomplete export. Check the original download.")


def day(value):
    require(isinstance(value, str) and date.fromisoformat(value).isoformat() == value)
    return value


def values(row, selection):
    require(isinstance(row, dict) and "error" not in row and "next" not in row)
    card, game = row["card_id"], row["game_code"]
    require(isinstance(card, str) and str(UUID(card)) == card)
    require(isinstance(game, str) and game and game == selection.get("game", game))
    stamp = row["price_date"]
    if selection["kind"] == "cards":
        cents = row["current_price_cents"]
        require(cents is None or (type(cents) is int and 0 <= cents < 2**63))
        require(all(isinstance(row[k], str) and row[k] for k in ("set_code", "name")))
        optional = [row[k] for k in ("collector_number", "rarity", "image_url")]
        require(all(x is None or isinstance(x, str) for x in optional))
        if stamp is not None:
            require(isinstance(stamp, str) and re.fullmatch(r"\d{4}-\d\d-\d\d(?:T00:00:00(?:\.000)?Z)?", stamp))
            stamp = day(stamp[:10])
        return card, game, row["set_code"], row["name"], *optional, cents, stamp

    require(day(stamp) >= selection.get("updated_since", "0001-01-01"))
    require(row["price_lane"] == "raw" and isinstance(row["source"], str) and row["source"])
    require(row["printing"] is None or isinstance(row["printing"], str))
    amounts = [row["avg_price"], row["min_price"]]
    for amount in amounts:
        require(amount is None or isinstance(amount, str) and re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", amount))
    return card, game, row["printing"], row["price_lane"], row["source"], stamp, *amounts


def read_page(part, selection):
    info = json.loads((part / "page.json").read_bytes())
    require(type(info.get("rows")) is int and info["selection"] == selection)
    count = 0
    with (part / "rows.ndjson").open("rb") as stream:
        for line in stream:
            require(line.endswith(b"\n"))
            yield values(json.loads(line), selection)
            count += 1
    require(count == info["rows"])


def load(database, folders):
    totals = {"cards": 0, "prices": 0}
    with closing(sqlite3.connect(database)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        if db.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchone():
            marker = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='pullprice_meta'")
            if not marker.fetchone() or db.execute("SELECT version FROM pullprice_meta").fetchall() != [(1,)]:
                raise ExportError("Use a dedicated PullPrice SQLite file.")
        for sql in SCHEMA:
            db.execute(sql)
        db.execute("INSERT OR IGNORE INTO pullprice_meta VALUES (1)")
        for folder in folders:
            first = json.loads((folder / "part-00000001/page.json").read_bytes())
            require(isinstance(first, dict) and isinstance(first.get("selection"), dict))
            selection = first["selection"]
            kind = selection.get("kind")
            require(kind in UPSERT)
            if "updated_since" in selection:
                day(selection["updated_since"])
            pages, cursor, _ = checkpoint(folder, selection)
            require(pages and cursor is None)
            for n in range(1, pages + 1):
                part = folder / f"part-{n:08d}"
                totals[kind] += db.executemany(UPSERT[kind], read_page(part, selection)).rowcount
    return totals


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("exports", nargs="+", type=Path, help="Completed directories, oldest first")
    args = parser.parse_args()
    try:
        result = load(args.database, args.exports)
    except (ExportError, OSError, KeyError, TypeError, ValueError, sqlite3.Error) as error:
        sys.exit(f"Import failed. No changes committed. {error}")
    print(f"Committed {result['cards']} card rows and {result['prices']} price rows including updates.")
