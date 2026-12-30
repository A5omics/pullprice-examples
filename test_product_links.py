"""Direct input, privacy and fallback checks for the Python quickstart."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

import quickstart as q


class ProductLinks(unittest.TestCase):
    def test_normalize_only_explicit_product_ids(self):
        for text in ("517045", "https://www.tcgplayer.com/product/517045",
                     "https://tcgplayer.com/product/517045/",
                     "https://WWW.TCGPLAYER.com/product/517045/charizard-ex?utm_tag=private#details"):
            self.assertEqual(q.product_id(text), 517045)

    def test_reject_ambiguous_and_foreign_inputs(self):
        prefix = "https://www.tcgplayer.com/product/"
        for text in ("0", "00017", "1e2", "１２", "1.0", "-1", "id:4", "1234567890",
                     "http://tcgplayer.com/product/1", "https://tcgplayer.com.evil.example/product/1",
                     "https://evil.example@tcgplayer.com/product/1", "https://tcgplayer.com:9000/product/1",
                     "https://tcgplayer.com/search?product=517045", prefix+"5/../6", prefix+"5/%2e%2e",
                     prefix+"5/.", prefix+"5//6", prefix+"5/abc/def", prefix+"5\\x",
                     prefix+"5\n", prefix+"5?"+("x"*512), prefix+"5 6", prefix+"+5", prefix+"5x"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                q.product_id(text)

    def test_unknown_product_never_triggers_a_partial_quote(self):
        for ids in [[999999999], [517045, 999999999], [999999999, 517045, 551458]]:
            with self.assertRaises(q.OutsideSample) as caught:
                q.compare(products=ids, read=lambda *_: self.fail("unexpected download"))
            report = caught.exception.report
            self.assertEqual(report["outsideProductIds"], [999999999])
            self.assertEqual(report["products"], [])
            self.assertNotIn("history", report)
            if len(ids) <= 2:
                self.assertEqual(report["preview"], "https://api.pull-price.com/try?via=github&product="
                                 + "&compare=".join(map(str, ids)))
            else:
                self.assertNotIn("preview", report)

    def test_cli_drops_tracking_and_rejects_duplicate_after_parsing(self):
        link = "https://www.tcgplayer.com/product/517045/charizard?tracking=private#details"
        for other in ("517045", "999999999", "https://bad.example/product/2?token=private"):
            result = subprocess.run([sys.executable, "-B", str(Path(q.__file__)), "--products", link, other],
                                    capture_output=True, text=True, timeout=8)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout, "")
            self.assertNotIn("private", result.stderr)
            if other == "999999999":
                self.assertEqual(json.loads(result.stderr)["outsideProductIds"], [999999999])

    def test_full_catalog_recovery_preserves_order_and_never_downloads(self):
        from unittest.mock import patch
        ids = [517045, 724662, 630870, *range(900000001, 900000008)]
        for size in range(1, 11):
            selected = ids[:size] if size > 1 else [724662]
            with patch.object(q.sys, "version_info", (3, 10)), self.assertRaises(q.OutsideSample) as error:
                q.compare(products=selected, read=lambda *_: self.fail("unexpected download"))
            report = error.exception.report
            api = report["api"]
            self.assertEqual(api["productIds"], selected)
            self.assertEqual(api["prices"].split(), ["python3", "pullprice.py", *map(str, selected)])
            self.assertEqual(api["history"].split(), ["python3", "pullprice.py", "--history", "30",
                                                      "--observed-only", *map(str, selected)])
            self.assertEqual(api["signup"], report["preview"] + "#selected-api" if size <= 2 else
                             "https://api.pull-price.com/signup?via=github")
            self.assertEqual(report["products"], [])

    def test_older_python_and_invalid_command_arguments(self):
        from unittest.mock import patch
        with patch.object(q.sys, "version_info", (3, 9)):
            api = q.OutsideSample([724662], [724662]).report["api"]
            self.assertNotIn("prices", api)
            self.assertNotIn("history", api)
            self.assertIn("3.10", api["setup"])
        for bad in [True, "555; echo x", 0, -1, 1000000000]:
            with self.assertRaises(ValueError):
                q.OutsideSample([bad], [bad])

    @unittest.skipIf(sys.version_info < (3, 10), "The history client requires Python 3.10+")
    def test_recovered_history_respects_plan_limits_and_input_order(self):
        from unittest.mock import patch
        from pullprice import get_history
        from test_history import batch
        ids = [517045, 724662, 630870]
        with self.assertRaises(q.OutsideSample) as error:
            q.compare(products=ids)
        args = error.exception.report["api"]["history"].split()
        account = dict(plan=dict(historyBatchSize=2, historyDays=7), usage=dict(remaining=2))
        pages = [batch(724662, 517045, days=7), batch(630870, days=7)]
        for page in pages:
            for row in page["data"]:
                row["history"] = [point for point in row["history"] if point["observed"]]
        with patch("pullprice._request", side_effect=[account, *pages]) as request:
            results = get_history(args[5:], days=int(args[3]), observed_only=True, key="fixture")
        self.assertEqual([x["tcgplayerProductId"] for x in results], ids)
        self.assertTrue(all(x["windowLimited"] for x in results))
        self.assertEqual([call.args[0] for call in request.call_args_list], [
            "/v1/me", "/v1/history?tcgplayer_ids=517045,724662&days=7&observed_only=true",
            "/v1/history?tcgplayer_ids=630870&days=7&observed_only=true"])
