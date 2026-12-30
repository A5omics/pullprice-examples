import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from unittest.mock import patch

import card_links as c
import uuid_prices
import uuid_history

A = "https://pull-price.com/cards/pokemon/mew-23237/dodrio-085-165"
B = "https://pull-price.com/cards/onepiece/OP-PR/koby-cs-26-27-event-pack-p-092"
UID = "9f0a1519-ce0d-4b76-bfa0-49b5cfa1feb6"
OTHER = "77946dc2-4d7c-4b7d-8b11-e3a1ce36c316"


def prop(name, value):
    return {"@type": "PropertyValue", "name": name, "value": value}


def page(url=A, uid=UID, pid="516654", finish="Holofoil", **changes):
    p = {"@type": "Product", "@id": url + "#card", "url": url, "name": "Card",
         "identifier": [prop("PullPrice card ID", uid)],
         "additionalProperty": [prop("Set", "Test"), prop("Collector number", "085/165")]}
    if pid is not None:
        p["identifier"].append(prop("TCGplayer product ID", pid))
    if finish is not None:
        p["additionalProperty"].append(prop("Headline printing", finish))
    p.update(changes)
    return f'<link href="{url}" rel="canonical"><script type="application/ld+json">{json.dumps(p)}</script>'


class Links(unittest.TestCase):
    def test_query_and_fragment_stay_local_and_inventory_fits_both_clients(self):
        calls = []
        def read(path):
            calls.append(path)
            return page(B, OTHER, "710257") if "OP-PR" in path else page()
        cards = c.resolve([B + "/?token=secret", A + "#secret"], read=read)
        self.assertEqual(calls, [s.split(".com")[1] for s in [B, A]])
        self.assertNotIn("secret", json.dumps(cards))
        items = c.inventory(cards)
        self.assertEqual(list(uuid_history._items(items)), [OTHER, UID])
        self.assertEqual(uuid_prices._selection(items)[1], {OTHER: 710257, UID: 516654})

    def test_reject_all_bad_inputs_before_read(self):
        for bad in [A, A + "#x", A.replace(".com", ".com.evil"), A.replace("https:", "http:"),
                    A + "/..", A + "%23", A + "\n", A.replace("pokemon", ".."), A + "/more", 123]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                c.resolve([A, bad], read=lambda _: self.fail())
        for bad in [[], [A, B, A], A]:
            with self.assertRaises(ValueError):
                c.resolve(bad, read=lambda _: self.fail())

    def test_product_and_canonical_must_agree(self):
        for text in [page(B), page() + page(), page().replace(A, B, 1), page(uid="not-a-uuid"),
                     page(pid="123.0"), page(pid=12), page(**{"@id": B + "#card"}),
                     page().replace('"name": "Card"', '"name":"Other","name":"Card"'),
                     page(identifier=[prop("PullPrice card ID", UID)] * 2)]:
            with self.assertRaises(ValueError):
                c.resolve([A], read=lambda _: text)

    def test_related_and_incomplete_pages_cannot_supply_finish(self):
        for html, status in [(page(isRelatedTo={"url": B}), "related_card"),
                             (page(finish=None), "missing_printing"), (page(pid=None), "missing_product")]:
            rows = c.resolve([A], read=lambda _: html)
            self.assertEqual(rows[0]["status"], status)
            with self.assertRaises(ValueError):
                c.inventory(rows)

    def test_shared_identity_fails(self):
        for text in [page(B, UID, "111"), page(B, OTHER)]:
            with self.assertRaises(ValueError):
                c.resolve([A, B], read=lambda path: page() if "pokemon" in path else text)

    def test_fixed_host_no_auth_no_redirect_and_bounded_read(self):
        with patch.object(c, "HTTPSConnection") as connection:
            conn = connection.return_value
            r = conn.getresponse.return_value
            r.headers.get_content_type.return_value = "text/html"
            r.length = None
            r.status = 302
            with self.assertRaises(ValueError):
                c.resolve([A])
            r.read.assert_not_called()
            r.status = 200
            r.read.return_value = b"a" * (c.LIMIT + 1)
            with self.assertRaises(ValueError):
                c.resolve([A])
            r.read.return_value = page().encode()
            r.length = len(r.read.return_value) + 1
            with self.assertRaises(ValueError):
                c.resolve([A])
            r.length = None
            self.assertEqual(c.resolve([A + "?private=1"])[0]["cardId"], UID)
            connection.assert_called_with("pull-price.com", timeout=12)
            self.assertEqual(conn.request.call_args.args, ("GET", "/cards/pokemon/mew-23237/dodrio-085-165"))
            self.assertEqual(set(conn.request.call_args.kwargs["headers"]), {"Accept", "User-Agent"})

    def test_cli_exclusive_create_and_no_partial_output(self):
        with tempfile.TemporaryDirectory() as d, patch.object(c, "resolve") as resolve:
            file = Path(d) / "inventory.json"
            resolve.return_value = [c._card(c._path(A), lambda _: page())]
            with patch("sys.argv", ["card_links.py", A, "--save", str(file)]), redirect_stderr(io.StringIO()):
                with redirect_stdout(io.StringIO()) as out:
                    c.main()
                self.assertEqual(json.loads(out.getvalue())["saved"], 1)
                before = file.read_bytes()
                with self.assertRaises(SystemExit):
                    c.main()
                self.assertEqual(file.read_bytes(), before)
                resolve.side_effect = ValueError("private")
                with self.assertRaises(SystemExit), redirect_stdout(io.StringIO()) as out:
                    c.main()
                self.assertEqual(out.getvalue(), "")


class CardLinks(unittest.TestCase):
    def compare(self, links, *, html=None, transform=lambda s: s):
        from quickstart import compare_links
        url = A
        from datetime import date
        from public_prices import HEADER
        DAY = date(2026, 12, 30)

        def read(edition):
            self.assertEqual(edition, "pokemon-151")
            return transform(HEADER + f"\n516654,1,085/165,Dodrio,Holofoil,2.34,market,{DAY},{url}\n")
        return compare_links(links, today=DAY, page_read=lambda _: html or page(), read=read)

    def test_verified_link(self):
        url = A
        r = self.compare([url + "?private=hidden#fragment"])
        q, = r["products"]
        self.assertEqual((q["cardId"], q["card"], q["marketUsdCents"]), (UID, url, 234))
        self.assertNotIn("private", str(r))
        self.assertTrue(r["history"]["command"].endswith(" 516654"))

    def test_no_market(self):
        url = A
        DAY = "2026-12-30"
        for replacement in ["2.34,low_ask," + str(DAY), "2.34,market,2020-01-01", ",,"]:
            q, = self.compare([url], transform=lambda s: s.replace("2.34,market," + str(DAY), replacement))["products"]
            self.assertIsNone(q["marketUsdCents"])

    def test_reject_identity_drift(self):
        url = A
        for html in [page(finish="Normal"), page(pid=None), page(isRelatedTo={}), page(finish=None),
                     page().replace("085/165", "085/166")]:
            with self.assertRaises(ValueError):
                self.compare([url], html=html)
        with self.assertRaises(ValueError):
            self.compare([url], transform=lambda s: s.replace(url, url + "-other"))

    def test_invalid_pair_never_fetches(self):
        from quickstart import compare_links
        url = A
        for bad in [url + "?other=1", url.replace(".com", ".com.example"), url + "/more"]:
            with self.assertRaises(ValueError):
                compare_links([url, bad], page_read=lambda _: self.fail(), read=lambda _: self.fail())
