import unittest
from datetime import date
from unittest.mock import patch
import public_prices as p

EDITION = "fab-part-the-mistveil"
ROW = '551458,1,MST001,"Nuu, Alluring Desire",Normal,0.31,market,2026-12-22,https://pull-price.com/cards/flesh-blood-tcg/mst-23476/nuu'


def check(*rows, number="mst001"):
    return p.lookup(EDITION, number, read=lambda _: "\r\n".join([p.HEADER, *rows]), today=date(2026, 12, 29))


class PublicPrices(unittest.TestCase):
    def test_variants(self):
        other = ROW.replace("551458", "543928").replace("Normal", "Cold Foil").replace("0.31", "93.48")
        result = check(ROW, other)
        self.assertEqual(result["matches"], 2)
        self.assertEqual([x["marketUsdCents"] for x in result["products"]], [31, 9348])
        self.assertTrue(result["products"][1]["preview"].endswith("product=543928"))
        self.assertEqual(check(ROW, number="MST1")["matches"], 0)
        double = "WTR001 // WTR003"
        self.assertEqual(check(ROW.replace("MST001", double), number=double)["matches"], 1)

    def test_name_and_product_lookup_without_a_number(self):
        def run(**kwargs):
            return p.lookup(EDITION, read=lambda _: p.HEADER + "\n" + ROW.replace("MST001", ""),
                            today=date(2026, 12, 29), **kwargs)
        self.assertEqual(run(name="NUU"), run(product=551458))
        self.assertEqual(run(name="alluring")["matches"], 1)
        self.assertEqual(run(product=543928)["matches"], 0)
        for case in [dict(), dict(name="ab"), dict(product=True), dict(name="Nuu", number="MST001")]:
            with self.assertRaises(ValueError):
                run(**case)

    def test_name_only_matches_offline_punctuation_without_guessing_a_printing(self):
        other = ROW.replace("551458", "543928").replace("Desire", "Desire (Marvel)")
        def search(term, rows=(ROW, other)):
            result = p.lookup(EDITION, name=term, today=date(2026, 12, 29),
                              read=lambda _: "\n".join([p.HEADER, *rows]))
            return [entry["tcgplayerProductId"] for entry in result["products"]]
        for query in ("Nuu Alluring Desire", "Núu   Alluring", "Nuu, Alluring", "Nuu-Alluring"):
            self.assertEqual(search(query), [551458, 543928])
        self.assertEqual(search("Desire Marvel"), [543928])
        self.assertEqual(search("Gardenias Vigor", [ROW.replace("Nuu, Alluring Desire", "Gardenia’s Vigor")]), [551458])
        self.assertEqual(search("..."), [])
        self.assertEqual(search("N.u"), [])
        self.assertEqual(search("Nuu #MST1"), [])
        self.assertEqual(search("Nuu Alluring #MST001"), [551458, 543928])

    def test_combined_name_and_exact_number(self):
        marvel = ROW.replace("551458", "543928").replace("Desire", "Desire (Marvel)")
        def run(value):
            return p.lookup(EDITION, name=value, today=date(2026, 12, 29),
                            read=lambda _: "\n".join([p.HEADER, ROW, marvel]))
        self.assertEqual(run("Nuu Alluring #mst001")["matches"], 2)
        self.assertEqual(run("Núu #MST001")["matches"], 2)
        self.assertEqual(run("Marvel #MST001")["products"][0]["tcgplayerProductId"], 543928)
        for value in ("Nuu #MST1", "Cloud #MST001", "Nuu #MST002"):
            self.assertEqual(run(value)["matches"], 0)
        for bad in ("Nuu #", "Nuu ##1", "Nuu #1#2", "Nu #1", "Nuu #*", "... #1"):
            with self.assertRaises(ValueError):
                p.lookup(EDITION, name=bad, read=lambda _: self.fail("unexpected download"))

    def test_exclusions(self):
        for row, status in [(ROW.replace("market", "low_ask"), "not_market"),
                            (ROW.replace("Normal", ""), "unknown_finish"),
                            (ROW.replace("12-22", "12-21"), "too_old"),
                            (ROW.replace("0.31,market,2026-12-22", ",,"), "missing")]:
            product = check(row)["products"][0]
            self.assertEqual(product["status"], status)
            self.assertIsNone(product["marketUsdCents"])

    def test_bad_inputs(self):
        for rows in [[], [ROW, ROW], [ROW.replace("0.31", "NaN")],
                     [ROW.replace("12-22", "12-30")], [ROW.replace("mst-23476", "other")]]:
            with self.assertRaises(ValueError):
                check(*rows)

    @patch("http.client.HTTPSConnection")
    def test_fixed_request(self, make):
        conn = make.return_value
        response = conn.getresponse.return_value
        response.status = 200
        response.getheader.return_value = "identity"
        response.headers.get_content_type.return_value = "text/csv"
        data = (p.HEADER + "\n" + ROW + "\n").encode()
        response.read.return_value = data
        response.length = len(data)
        p.lookup(EDITION, "MST001", today=date(2026, 12, 29))
        self.assertEqual(conn.request.call_args.args, ("GET", "/prices/fab-part-the-mistveil.csv"))
        self.assertEqual(set(conn.request.call_args.kwargs["headers"]), {"Accept", "User-Agent", "Accept-Encoding"})
        response.length += 1
        with self.assertRaises(ValueError):
            p.download(EDITION)
        response.status = 302
        with self.assertRaises(ValueError):
            p.download(EDITION)
        with self.assertRaises(ValueError):
            p.download("../../dashboard")
        self.assertEqual(make.call_count, 3)

    @patch("http.client.HTTPSConnection")
    def test_synthetic_traffic_requires_explicit_flag(self, make):
        conn = make.return_value
        r = conn.getresponse.return_value
        r.status, r.length = 200, None
        r.headers.get_content_type.return_value = "text/csv"
        r.getheader.return_value = "identity"
        r.read.return_value = (p.HEADER + "\n").encode()
        for value in (None, "0", "true", "1", "1\n", "private-data"):
            env = {} if value is None else {"PULLPRICE_SYNTHETIC_CHECK": value}
            with patch.dict("os.environ", env, clear=True):
                p.download(EDITION)
            expected = "PullPrice/1.0 (synthetic check)" if value == "1" else "PullPrice-Examples/1.0"
            self.assertEqual(conn.request.call_args.kwargs["headers"]["User-Agent"], expected)

    @patch("http.client.HTTPSConnection")
    def test_compressed_checklist(self, make):
        import gzip
        conn = make.return_value
        response = conn.getresponse.return_value
        response.status = 200
        response.headers.get_content_type.return_value = "text/csv"
        raw = (p.HEADER + "\r\n" + ROW + "\r\n").encode()
        zipped = gzip.compress(raw)

        def fetch(data, encoding="gzip"):
            response.getheader.return_value = encoding
            response.read.return_value = data
            response.length = None
            return p.download(EDITION)

        self.assertEqual(fetch(zipped, "GZip"), raw.decode())
        self.assertEqual(conn.request.call_args.kwargs["headers"]["Accept-Encoding"], "gzip")
        self.assertEqual(fetch(raw, "identity"), raw.decode())
        for bad in (zipped[:-1], zipped + zipped, zipped + b"x", raw, gzip.compress(raw[:-2]),
                    zipped[:-6] + b"broken"):
            with self.assertRaises(ValueError):
                fetch(bad)
        with self.assertRaises(ValueError):
            fetch(zipped, "br")
        with patch.object(p, "LIMIT", 512):
            self.assertEqual(len(fetch(gzip.compress(b"a" * 511 + b"\n"))), 512)
            with self.assertRaises(ValueError):
                fetch(gzip.compress(b"a" * 512 + b"\n"))
            with self.assertRaises(ValueError):
                fetch(gzip.compress(b"a" * 1000000 + b"\n"))
        self.assertEqual(conn.close.call_count, make.call_count)

    def test_prize_pack_keeps_charizard_v_printings_distinct(self):
        edition = "pokemon-prize-pack-series"
        prefix = "https://pull-price.com/cards/pokemon/prize-pack-series-cards-22880/"
        rows = [p.HEADER,
                "475982,1,019/189,Charizard V,Holofoil,1.25,market,2026-12-29," + prefix + "a",
                "495194,1,017/172,Charizard V,Holofoil,2.50,low_ask,2026-12-29," + prefix + "b"]
        def get(**kwargs):
            return p.lookup(edition, read=lambda _: "\n".join(rows), today=date(2026, 12, 29), **kwargs)
        self.assertEqual(get(name="Charizard V")["matches"], 2)
        self.assertEqual(get(number="019/189")["products"][0]["tcgplayerProductId"], 475982)
        self.assertIsNone(get(product=495194)["products"][0]["marketUsdCents"])
