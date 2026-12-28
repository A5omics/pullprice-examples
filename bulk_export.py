"""Save PullPrice Business exports one complete NDJSON page at a time (Python 3.10+)."""
import argparse
import json
import os
import re
import shutil
import sys
import tempfile
from http.client import HTTPSConnection, HTTPException
from pathlib import Path
from urllib.parse import urlencode


class ExportError(Exception):
    pass


def fetch(kind, params, key):
    conn = HTTPSConnection("api.pull-price.com", timeout=90)
    try:
        conn.request("GET", "/v1/export/" + kind + "?" + urlencode(params), headers={
            "Authorization": "Bearer " + key,
            "Accept": "application/x-ndjson",
            "User-Agent": "PullPrice-Bulk/1.0",
        })
        response = conn.getresponse()
        if response.status != 200:
            hint = {400: "Check filters and cursor.", 401: "Check PULLPRICE_KEY.",
                    403: "Bulk export requires Business.", 429: "Wait before retrying."}
            raise ExportError(f"HTTP {response.status}. " + hint.get(response.status, "Check service status."))
        if response.getheader("Content-Type", "").split(";")[0] != "application/x-ndjson":
            raise ExportError("Expected NDJSON.")
        yield from response
    finally:
        conn.close()


def checkpoint(folder, selection):
    parts = sorted(p for p in folder.iterdir() if re.fullmatch(r"part-\d{8}", p.name))
    cursor = None
    seen = set()
    for n, part in enumerate(parts, 1):
        if part.name != f"part-{n:08d}" or part.is_symlink() or not (part / "rows.ndjson").is_file():
            raise ExportError("Incomplete page sequence. Use a fresh directory.")
        info = json.loads((part / "page.json").read_bytes())
        if not isinstance(info, dict) or info.get("selection") != selection or "next" not in info:
            raise ExportError("Different export or invalid checkpoint. Use a fresh directory.")
        if info.get("cursor") != cursor or (n > 1 and cursor is None):
            raise ExportError("Broken cursor chain. Use a fresh directory.")
        cursor = info["next"]
        if cursor is not None:
            check_cursor(cursor, seen)
            seen.add(cursor)
    return len(parts), cursor, seen


def check_cursor(cursor, seen):
    if not isinstance(cursor, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,200}", cursor) or cursor in seen:
        raise ExportError("Missing, invalid or repeated cursor.")


def save_page(lines, path, selection, cursor, seen):
    tmp = Path(tempfile.mkdtemp(dir=path.parent, prefix=".pending-"))
    try:
        count, marker, following = 0, False, None
        with (tmp / "rows.ndjson").open("xb") as out:
            for line in lines:
                if marker or not line.endswith(b"\n"):
                    raise ExportError("Unexpected data after the footer or an incomplete line.")
                row = json.loads(line)
                if not isinstance(row, dict) or "error" in row:
                    raise ExportError("Interrupted export. Rerun the same command.")
                if set(row) == {"next"}:
                    marker, following = True, row["next"]
                    if following is not None:
                        check_cursor(following, seen)
                    continue
                required = "current_price_cents" if selection["kind"] == "cards" else "avg_price"
                if not row.get("card_id") or required not in row or "next" in row:
                    raise ExportError("Unexpected row format.")
                if selection.get("game") and row.get("game_code") != selection["game"]:
                    raise ExportError("Unexpected game.")
                out.write(line)
                count += 1
        if not marker:
            raise ExportError("Missing footer. Rerun the same command.")
        info = {"selection": selection, "cursor": cursor, "next": following, "rows": count}
        (tmp / "page.json").write_text(json.dumps(info) + "\n", encoding="utf-8")
        if path.exists():
            raise ExportError("Page already exists. Run one writer per directory.")
        tmp.rename(path)
        return following, count
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)


def run(args, key, request=fetch):
    folder = args.output
    folder.mkdir(parents=True, exist_ok=True)
    params = {k: v for k, v in {"game": args.game, "updated_since": args.updated_since}.items() if v}
    selection = {"kind": args.kind, **params}
    n, cursor, seen = checkpoint(folder, selection)
    if n and cursor is None:
        print("Already complete. Use a fresh directory for a new snapshot.")
        return
    for _ in range(args.max_pages):
        opts = dict(params, page_size=args.page_size)
        if cursor is not None:
            opts["cursor"] = cursor
        part = folder / f"part-{n + 1:08d}"
        cursor, count = save_page(request(args.kind, opts, key), part, selection, cursor, seen)
        print(f"{part.name} saved with {count} rows.")
        n += 1
        if cursor is None:
            print("Complete.")
            return
        seen.add(cursor)
    print("Paused. Rerun the same command to continue.")


def parse(argv):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("kind", choices=["cards", "prices"])
    p.add_argument("output", type=Path, help="Directory for this export only")
    p.add_argument("--game")
    p.add_argument("--updated-since", help="Inclusive UTC date, YYYY-MM-DD")
    p.add_argument("--page-size", type=int, help="Cards scanned per page")
    p.add_argument("--max-pages", type=int, default=1, help="Requests per run (default 1)")
    args = p.parse_args(argv)
    limit = 5000 if args.kind == "cards" else 250
    if args.page_size is None:
        args.page_size = 1000 if args.kind == "cards" else 50
    if args.max_pages < 1 or not 1 <= args.page_size <= limit or args.game == "" or args.updated_since == "":
        p.error(f"Use 1 to {limit} cards, a positive page count and nonempty filters.")
    return args


if __name__ == "__main__":
    args = parse(sys.argv[1:])
    key = os.getenv("PULLPRICE_KEY")
    if not key:
        sys.exit("Set PULLPRICE_KEY in your server environment.")
    try:
        run(args, key)
    except ExportError as exc:
        sys.exit(str(exc))
    except (OSError, ValueError, HTTPException):
        sys.exit("Could not complete the page. Check the connection, output directory and checkpoint.")
