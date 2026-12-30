import io
import gzip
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
            r.getheader.return_value = "identity"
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
            self.assertEqual(set(conn.request.call_args.kwargs["headers"]), {"Accept", "Accept-Encoding", "User-Agent"})

    def test_gzip_identity_parity_and_size_boundary(self):
        with patch.object(c, "HTTPSConnection") as connection:
            conn = connection.return_value
            r = conn.getresponse.return_value
            r.headers.get_content_type.return_value = "text/html"
            r.status = 200
            for encoding in ["identity", "GZip"]:
                raw = page().encode().ljust(c.LIMIT)
                data = raw if encoding == "identity" else gzip.compress(raw)
                r.length = len(data)
                r.read.return_value = data
                r.getheader.return_value = encoding
                self.assertEqual(c.resolve([A + "?token=discard"])[0]["cardId"], UID)
                self.assertEqual(conn.request.call_args.kwargs["headers"]["Accept-Encoding"], "gzip")
                self.assertNotIn("discard", str(conn.request.call_args))
                r.read.assert_called_with(c.LIMIT + 1)
            self.assertEqual(conn.close.call_count, 2)

    def test_reject_invalid_gzip_trailers_extra_members_and_expansion(self):
        data = gzip.compress(page().encode())
        corrupt = data[:-8] + bytes([data[-8] ^ 1]) + data[-7:]
        with patch.object(c, "HTTPSConnection") as connection:
            conn = connection.return_value
            r = conn.getresponse.return_value
            r.headers.get_content_type.return_value = "text/html"
            r.status = 200
            cases = [("gzip", b"bad"), ("gzip", data[:-1]), ("gzip", data + b"junk"),
                     ("gzip", data + data), ("gzip", corrupt), ("br", data), ("gzip, gzip", data),
                     ("gzip", gzip.compress(page().encode().ljust(c.LIMIT + 1)))]
            for encoding, wire in cases:
                r.length = len(wire)
                r.read.return_value = wire
                r.getheader.return_value = encoding
                with self.subTest(encoding=encoding, size=len(wire)), self.assertRaises(ValueError):
                    c.resolve([A])
            self.assertEqual(conn.close.call_count, len(cases))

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


class DirectRequests(unittest.TestCase):
    def run_cli(self, *args, reply=None, key="private", read=lambda _: page(), exit_code=0):
        out, err = io.StringIO(), io.StringIO()
        with patch.dict(c.os.environ, {"PULLPRICE_KEY": key}), patch("sys.argv", ["card_links.py", *args]), \
                redirect_stdout(out), redirect_stderr(err), patch.object(c, "_download", side_effect=read) as fetch, \
                patch.object(uuid_prices.api, "_request", side_effect=[reply]) as request:
            if exit_code:
                with self.assertRaises(SystemExit) as failure:
                    c.main()
                self.assertEqual(failure.exception.code, exit_code)
                self.assertEqual(out.getvalue(), "")
            else:
                c.main()
        self.assertNotIn("private", out.getvalue() + err.getvalue() + str(fetch.call_args_list))
        return json.loads(out.getvalue()) if not exit_code else err.getvalue(), request, fetch

    def test_concurrent_pages_one_batch_reversed_response(self):
        from threading import Barrier
        from test_uuid_prices import batch, card
        from datetime import date
        gate = Barrier(2, timeout=5)
        def read(path):
            gate.wait()
            return page(B, OTHER, "710257") if "OP-PR" in path else page()
        first = dict(card(UID), tcgplayerProductId=516654)
        second = dict(card(OTHER), tcgplayerProductId=710257, game="onepiece")
        with patch.object(uuid_prices, "_today", return_value=date(2026, 12, 30)):
            result, request, _ = self.run_cli("--prices", A + "?private", B, read=read, reply=batch(second, first))
        request.assert_called_once_with("/v1/cards?ids=" + UID + "," + OTHER +
                                        "&fields=game,name,tcgplayerProductId,market", "private")
        self.assertEqual([r["cardId"] for r in result["prices"]], [UID, OTHER])
        self.assertEqual([r["priceUSD"] for r in result["prices"]], ["1.23", "1.23"])

    def test_wrong_product_has_no_price(self):
        from test_uuid_prices import batch, card
        result, _, _ = self.run_cli("--prices", A, reply=batch(card(UID)))
        self.assertIsNone(result["prices"][0]["priceUSD"])

    def test_history_cap_and_mismatch(self):
        from test_uuid_history import batch
        for finish in ["Normal", "Foil"]:
            result, request, _ = self.run_cli("--history", "90", A, reply=batch(UID),
                                              read=lambda _: page(finish=finish))
            request.assert_called_once_with("/v1/history?ids=" + UID + "&days=90", "private")
            row, = result["history"]
            self.assertTrue(row["windowLimited"])
            self.assertEqual(row["days"], 30)
            self.assertEqual(row["status"], "ok" if finish == "Normal" else "printing_mismatch")
            self.assertEqual(len(row["points"]), 2 if finish == "Normal" else 0)

    def test_no_key_selection(self):
        err, req, _ = self.run_cli("--prices", B, A + "#private", key="", exit_code=1,
                                   read=lambda path: page(B, OTHER, "710257") if "OP-PR" in path else page())
        self.assertIn("https://api.pull-price.com/try?via=github&product=710257&compare=516654#selected-api", err)
        req.assert_not_called()

    def test_public_and_unidentified_never_use_key(self):
        self.run_cli(A)[1].assert_not_called()
        for html in [page(finish=None), page(pid=None), page(isRelatedTo={})]:
            self.run_cli(A, "--prices", read=lambda _: html, exit_code=1)[1].assert_not_called()

    def test_invalid_before_network(self):
        for flags in [["--history", "0"], ["--history", "91"], ["--prices", "--save", "file"]]:
            _, req, fetch = self.run_cli(A, *flags, exit_code=2)
            req.assert_not_called()
            fetch.assert_not_called()

    def test_failure_redacted(self):
        err, _, _ = self.run_cli(A, "--prices", reply=RuntimeError("private"), exit_code=1)
        self.assertIn("No verified result", err)


class RetailLinks(unittest.TestCase):
    link = "https://pull-price.com/cards/magic/war-2418/example"

    def sample(self):
        props = [prop("Set", "War"), prop("Collector number", "2"),
                 prop("Retail source", "MTGJSON"), prop("Retail printing language", "Japanese"),
                 prop("Retail date", "2026-12-27"), prop("Mana Pool Foil retail (USD) on 2026-12-27", "$8.25")]
        return page(self.link, additionalProperty=props) + (
            '<div class="note retail" id="retail"><b>Retail prices · Japanese</b>'
            '<p>2026-12-27 · via <a href="https://mtgjson.com/">MTGJSON</a></p>'
            '<table><tbody><tr><td>Mana Pool</td><td>Foil</td><td>$8.25</td></tr></tbody></table>'
            '<p>Prices are excluded from market history.</p></div>')

    def test_retail_separate_from_headline(self):
        calls = []
        def read(path):
            calls.append(path)
            return self.sample()
        card, = c.resolve([self.link + "?secret"], read=read, retail=True)
        self.assertEqual(calls, ["/cards/magic/war-2418/example"])
        self.assertIsNone(card["printing"])
        self.assertEqual(card["status"], "retail_only")
        self.assertEqual(card["retailReference"]["prices"], [
            dict(store="Mana Pool", finish="Foil", retailUsdCents=825)])
        with self.assertRaises(ValueError):
            c.inventory([card])
        self.assertNotIn("retailReference", c.resolve([self.link], read=read)[0])

    def test_invalid_reference_fails_closed(self):
        for old, new in [("Foil retail", "Nonfoil retail"), ("$8.25", "$8.75"),
                         ("Japanese", "German"), ("2026-12-27", "2026-02-31"),
                         ("MTGJSON", "other"), ("<tbody>", "<tbody><tr></tr>"),
                         ('"@type": "Product"', '"@type": "Product", "offers": {}'),
                         ("Retail date", "Headline printing")]:
            with self.subTest(old=old), self.assertRaises(ValueError):
                c.resolve([self.link], read=lambda _: self.sample().replace(old, new, 1), retail=True)
        for old, new in [("2026-12-27", "2099-12-27"), ("$8.25", "$0.00"), ("$8.25", "$8.251")]:
            with self.assertRaises(ValueError):
                c.resolve([self.link], read=lambda _: self.sample().replace(old, new), retail=True)

    def test_missing_and_wrong_game(self):
        with self.assertRaises(ValueError):
            c.resolve([self.link, A], read=lambda _: self.fail(), retail=True)
        card, = c.resolve([self.link], read=lambda _: page(self.link), retail=True)
        self.assertEqual(card["status"], "no_retail_reference")
        self.assertIsNone(card["retailReference"])

    def test_unnumbered_retail_still_requires_product_id(self):
        html = self.sample().replace(json.dumps(prop("Collector number", "2")) + ", ", "")
        card, = c.resolve([self.link], read=lambda _: html, retail=True)
        self.assertIsNone(card["number"])
        self.assertEqual(card["productId"], 516654)
        self.assertEqual(card["status"], "retail_only")
        with self.assertRaises(ValueError):
            c.resolve([self.link], read=lambda _: html.replace("TCGplayer product ID", "Other"), retail=True)


class QuickstartSelection(unittest.TestCase):
    def test_mixed_does_not_return_half_a_comparison(self):
        from datetime import date
        from quickstart import compare_links
        from public_prices import HEADER
        def read(path):
            return page(B, OTHER, "710257", "Foil") if "OP-PR" in path else page()
        csv = HEADER + f"\n516654,1,085/165,Dodrio,Holofoil,2.34,market,2026-12-30,{A}\n"
        pair = [B + "?private", A + "#private"]
        result = compare_links(pair, page_read=read, read=lambda _: csv, today=date(2026, 12, 30))
        self.assertEqual(result["status"], "outside_sample")
        self.assertEqual(result["outsideProductIds"], [710257])
        self.assertEqual(result["products"], [])
        self.assertNotIn("private", json.dumps(result))
        self.assertEqual(result["preview"], "https://api.pull-price.com/try?via=github&product=710257&compare=516654")
        self.assertEqual(result["api"]["signup"], result["preview"] + "#selected-api")
        self.assertEqual([r["cardId"] for r in result["cards"]], [OTHER, UID])
        with self.assertRaises(ValueError):
            compare_links(pair, page_read=read, read=lambda _: csv.replace("Holofoil", "Normal"))

    def test_outside_and_directory_conflicts(self):
        from quickstart import compare_links
        result = compare_links([B], page_read=lambda _: page(B, OTHER, "710257"), read=lambda _: self.fail())
        self.assertEqual(result["preview"], "https://api.pull-price.com/try?via=github&product=710257")
        for link, pid in [(A, "710257"), (B, "516654")]:
            with self.assertRaises(ValueError):
                compare_links([link], page_read=lambda _: page(link, OTHER, pid), read=lambda _: self.fail())

    def test_generated_commands_preserve_finish_without_forwarding_shell_text(self):
        from quickstart import compare_links
        from test_uuid_history import batch
        from test_uuid_prices import card, batch as prices
        finish = 'Foil (日本語) $HOME; echo private'
        result = compare_links([B], page_read=lambda _: page(B, OTHER, "710257", finish))
        for kind in ("prices", "history"):
            cmd = result["api"][kind]
            self.assertRegex(cmd, r"^[a-z0-9 :_.-]+$")
            self.assertNotIn("private", cmd)
            history = batch(OTHER)
            history["data"][0].update(game="onepiece", printing="Normal")
            history["data"][0]["history"].pop()
            payload = history if kind == "history" else prices(dict(card(OTHER), game="onepiece", tcgplayerProductId=710257))
            out = io.StringIO()
            with patch.object(c, "_download", side_effect=AssertionError("No page reads")) as download, \
                    patch.dict(c.os.environ, {"PULLPRICE_KEY": "test"}), patch("sys.argv", cmd.split()[1:]), \
                    patch.object(uuid_prices.api, "_request", return_value=payload) as req, redirect_stdout(out):
                c.main()
            download.assert_not_called()
            req.assert_called_once()
            row, = json.loads(out.getvalue())[kind]
            self.assertEqual(row["status"], "printing_mismatch")
            if kind == "history":
                self.assertTrue(req.call_args.args[0].endswith("days=30&observed_only=true"))
                self.assertEqual(row["points"], [])
            else:
                self.assertIsNone(row["priceUSD"])

    def test_bad_pins_before_request(self):
        pin = "710257:" + OTHER + ":onepiece:466f696c"
        for args in [[pin, pin], [pin + "0"], [pin + "00"], [pin + ";"], [pin.replace("710257", "0")],
                     [pin.replace("onepiece", "a/b")], [B], [pin, pin.replace("710257", "1")]]:
            with self.assertRaises(ValueError):
                c._pinned(args)


class UnconfirmedLinkTests(unittest.TestCase):
    def check_issue(self, html, reason, pair=False):
        from quickstart import compare_links, UnconfirmedPrinting
        urls = [A, B] if pair else [B]
        with self.assertRaises(UnconfirmedPrinting) as caught:
            compare_links([url + "?secret=hidden" for url in urls],
                          page_read=lambda path: page() if A.endswith(path) else html,
                          read=lambda _: self.fail("Unexpected quote request"))
        data = caught.exception.report
        self.assertEqual(data["status"], "unconfirmed_printing")
        issue = data["selection"][-1]
        self.assertEqual((issue["position"], issue["status"]), (len(urls), reason))
        self.assertTrue(issue["reason"])
        if pair:
            self.assertEqual(data["selection"][0], dict(position=1, status="identified", reason=None))
        self.assertEqual((data["matches"], data["products"]), (0, []))
        for token in ("hidden", "710257", "516654", OTHER, "signup", "preview", "command"):
            self.assertNotIn(token, json.dumps(data))

    def test_absent_finish(self):
        self.check_issue(page(B, OTHER, "710257", None), "missing_printing")

    def test_absent_product(self):
        self.check_issue(page(B, OTHER, None), "missing_product")

    def test_related_with_valid_card(self):
        self.check_issue(page(B, OTHER, "710257", isRelatedTo={"url": A}), "related_card", True)

    def test_missing_finish_with_valid_card(self):
        self.check_issue(page(B, OTHER, "710257", None), "missing_printing", True)
