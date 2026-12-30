import json
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import product_inventory as imp
import quickstart
from uuid_history import _items
from uuid_prices import _selection


def product(pid):
    return dict(tcgplayerProductId=pid, id=f"12345678-1234-1234-1234-{pid:012d}",
                name="Example", game="magic", setCode="fdn", collectorNumber="001",
                printing="Foil", status="quoted", price=2, asOf="2026-12-30")


class ProductImport(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "cards.json"
        fetch = patch.object(imp.pullprice, "get_quotes", return_value=[product(1), product(2)])
        self.read = fetch.start()
        self.addCleanup(fetch.stop)

    def test_terminal_handoff_runs_offline_from_another_directory(self):
        scripts = Path(__file__).resolve().parent
        def command(name, args):
            return subprocess.run([sys.executable, "-B", str(scripts / name), *args],
                                  cwd=self.path.parent, capture_output=True, text=True,
                                  env={"PATH": os.environ.get("PATH", "")}, timeout=10)
        ids = ["517045","724662","630870"]
        first = command("quickstart.py", ["--products", *ids])
        self.assertEqual(first.returncode, 1)
        plan = command("product_inventory.py", ids)
        self.assertEqual(plan.returncode, 0)
        generated = json.loads(first.stderr)["api"]["inventory"]
        self.assertEqual(generated, json.loads(plan.stdout)["command"])
        no_key = command("product_inventory.py", generated.split()[2:])
        self.assertEqual(no_key.returncode, 1)
        self.assertEqual(no_key.stdout, "")
        self.assertIn("PULLPRICE_KEY", no_key.stderr)
        self.assertEqual(list(self.path.parent.iterdir()), [])

    def test_link_filters_and_key_never_enter_plan(self):
        with patch.dict(os.environ, PULLPRICE_KEY="do-not-use"):
            plan = imp.prepare(["https://www.tcgplayer.com/product/1/example?tracking=private", "2"])
        self.read.assert_not_called()
        self.assertEqual(plan["productIds"], [1, 2])
        self.assertEqual(plan["signup"], "https://api.pull-price.com/try?via=github&product=1&compare=2#selected-api")
        self.assertNotRegex(json.dumps(plan), "private|do-not-use|example")

    def test_mixed_sample_handoff(self):
        ids = [517045, 724662, 630870]
        with self.assertRaises(quickstart.OutsideSample) as miss:
            quickstart.compare(products=ids)
        handoff = miss.exception.report["api"]
        plan = imp.prepare(list(map(str, ids)))
        self.assertEqual(plan["command"], handoff["inventory"])
        self.assertEqual(plan["signup"], handoff["signup"])
        self.assertTrue(plan["command"].endswith("517045 724662 630870"))
        self.read.assert_not_called()

    def test_limits_and_bad_inputs_fail_offline(self):
        for values in [[], ["0"], ["1", "https://tcgplayer.com/product/1"], ["x"],
                       ["https://example.com/product/2"], list(map(str, range(1,102)))]:
            with self.assertRaises(ValueError):
                imp.save(values, self.path)
        self.read.assert_not_called()
        self.assertFalse(self.path.exists())

    def test_save_100_distinct_rows_for_both_readers(self):
        ids = list(range(100,0,-1))
        self.read.return_value = list(map(product, ids))
        review = imp.save(list(map(str, ids)), self.path, key="secret")
        self.read.assert_called_once_with(ids, key="secret", market_only=True, max_age_days=7)
        saved = json.loads(self.path.read_text())
        self.assertEqual([c["productId"] for c in saved], ids)
        self.assertEqual(len(_items(saved)),100)
        self.assertEqual(len(_selection(saved)[0]),100)
        self.assertEqual(review[0]["marketUSD"],2)
        self.assertEqual(set(saved[0]), {"productId","cardId","game","printing","quantity"})
        self.assertNotIn("secret", self.path.read_text())
        if os.name == "posix":
            self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)

    def test_no_partial_output_for_invalid_mappings(self):
        for changes in (dict(id=None),dict(status="unknown_product"),dict(printing=None),
                        dict(printing="Foil\n"),dict(game=""),dict(tcgplayerProductId=3),
                        dict(id=product(1)["id"])):
            self.read.return_value = [product(1), dict(product(2), **changes)]
            with self.assertRaises(ValueError):
                imp.save(["1","2"],self.path)
            self.assertFalse(self.path.exists())

    def test_keep_identity_without_price(self):
        self.read.return_value = [dict(product(1), status="not_market",price=None,sourcePrice=10)]
        row, = imp.save(["1"],self.path)
        self.assertIsNone(row["marketUSD"])
        self.assertIsNone(row["marketDate"])
        self.assertNotIn("sourcePrice",row)
        self.assertEqual(json.loads(self.path.read_text())[0]["printing"],"Foil")

    def test_existing_file_not_opened_or_overwritten(self):
        self.path.write_text("keep")
        with self.assertRaises(FileExistsError):
            imp.save(["1"],self.path)
        self.read.assert_not_called()
        self.assertEqual(self.path.read_text(),"keep")

    def test_concurrent_file_wins(self):
        def race(*args, **kwargs):
            self.path.write_text("keep")
            return [product(1)]
        self.read.side_effect = race
        with self.assertRaises(FileExistsError):
            imp.save(["1"],self.path)
        self.assertEqual(self.path.read_text(),"keep")
        self.assertEqual(list(self.path.parent.iterdir()),[self.path])

    def test_review_is_read_only_and_keeps_recent_prices_separate(self):
        self.read.return_value = [
            product(1), dict(product(2), status="too_old", price=None, sourcePrice=99),
            dict(product(3), printing=None, status="no_quote", price=None),
            dict(tcgplayerProductId=4, status="unknown_product", price=None)]
        ids = ["1", "2", "3", "4"]
        report = imp.review_inventory(ids)
        self.read.assert_called_once()
        self.assertEqual(list(self.path.parent.iterdir()), [])
        self.assertEqual((report["requested"], report["written"], report["quoted"]), (4, 0, 1))
        self.assertFalse(report["complete"])
        self.assertEqual([r["productId"] for r in report["ready"]], [1, 2])
        self.assertIsNone(report["ready"][1]["marketUSD"])
        self.assertIsNone(report["ready"][1]["marketDate"])
        self.assertEqual([(r["productId"], r["reason"]) for r in report["excluded"]],
                         [(3, "missing_printing"), (4, "unknown_product")])
        with self.assertRaisesRegex(ValueError, "3, 4"):
            imp.save(ids, self.path)
        self.assertFalse(self.path.exists())
        saved = imp.review_inventory(ids, save_ready=self.path)
        self.assertEqual(saved, dict(report, written=2))
        self.assertEqual([x["productId"] for x in json.loads(self.path.read_text())], [1, 2])

    def test_empty_subset_creates_nothing(self):
        self.read.return_value = [dict(tcgplayerProductId=1, status="unknown_product", price=None)]
        report = imp.review_inventory(["1"], save_ready=self.path)
        self.assertEqual((report["ready"], report["quoted"], report["written"]), ([], 0, 0))
        self.assertEqual(list(self.path.parent.iterdir()), [])

    def test_subset_still_rejects_broken_responses(self):
        for changes in [dict(id=product(1)["id"]), dict(id="broken"), dict(printing=None),
                        dict(printing=3), dict(printing=" "), dict(game=None), dict(tcgplayerProductId=4)]:
            self.read.return_value = [product(1), dict(product(2), **changes)]
            with self.assertRaises(ValueError):
                imp.review_inventory(["1", "2"], save_ready=self.path)
            self.assertFalse(self.path.exists())

    def test_complete_inventory_and_existing_destination(self):
        ids = list(range(100, 0, -1))
        self.read.return_value = list(map(product, ids))
        args = list(map(str, ids))
        report = imp.review_inventory(args, save_ready=self.path, key="secret")
        self.assertTrue(report["complete"])
        self.assertEqual(report["written"], 100)
        self.assertEqual(report["excluded"], [])
        self.assertNotIn("secret", self.path.read_text())
        with self.assertRaises(FileExistsError):
            imp.review_inventory(args, save_ready=self.path)
        self.read.assert_called_once_with(ids, key="secret", market_only=True, max_age_days=7)

    def test_save_options_cannot_be_mixed_or_abbreviated(self):
        script = str(Path(imp.__file__).resolve())
        for args in [["--review", "--save-ready", "a"], ["--save", "a", "--save-ready", "b"],
                     ["--review", "--save", "a"], ["--save-r", "a"]]:
            result = subprocess.run([sys.executable, "-B", script, *args, "1"],
                                    cwd=self.path.parent, capture_output=True, timeout=10,
                                    env={"PATH": os.environ.get("PATH", "")})
            self.assertEqual(result.returncode, 2)
        self.assertEqual(list(self.path.parent.iterdir()), [])
