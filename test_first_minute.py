"""Exercise the README's first two examples offline, including a carried price."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
URL = "https://api.pull-price.com/examples/history.json"
BATCH = {"data": [
    {"tcgplayerProductId": 517045, "name": "A", "printing": "Holofoil", "history": [
        {"date": "2026-12-04", "observed": False, "avg": 30},
        {"date": "2026-12-02", "observed": True, "avg": 2.5},
        {"date": "2026-12-03", "observed": True, "avg": None},
        {"date": "2026-12-01", "observed": True, "avg": 4}]},
    {"tcgplayerProductId": 630870, "name": "B", "printing": "Normal", "history": []}]}
EXPECTED = "517045 A Holofoil 2026-12-02 USD 2.50\n630870 B Normal No observed average\n"


def example(language):
    return README.split("```" + language + "\n", 1)[1].split("\n```", 1)[0]


class FirstMinute(unittest.TestCase):
    def test_python(self):
        stub = f"""import io, urllib.request
def lookup(url, timeout):
    assert url.full_url == {URL!r} and timeout == 20
    assert url.get_header("User-agent") == "PullPrice-Python-Example/1.0"
    return io.BytesIO({json.dumps(BATCH).encode()!r})
urllib.request.urlopen = lookup
"""
        self.assertEqual(subprocess.check_output([sys.executable, "-c", stub + example("python")],
                                                 text=True, timeout=5), EXPECTED)

    @unittest.skipUnless(shutil.which("node"), "Requires Node.js 20+")
    def test_node(self):
        stub = f"""const fetch = async url => {{
          if (url !== {json.dumps(URL)}) throw new Error("Unexpected URL")
          return {{ok:true, json:async () => ({json.dumps(BATCH)})}}
        }}
"""
        self.assertEqual(subprocess.check_output(["node", "--input-type=module", "-e", stub + example("js")],
                                                 text=True, timeout=5), EXPECTED)

    def test_postman(self):
        collection = json.loads((ROOT / "PullPrice.postman_collection.json").read_text(encoding="utf-8"))
        public = collection["item"][0]
        self.assertEqual(public["auth"]["type"], "noauth")
        self.assertNotIn("PULLPRICE_KEY", json.dumps(public))
        self.assertEqual(public["item"][-1]["request"]["url"], "{{baseUrl}}/examples/history.json")
        self.assertIn("https://api.pull-price.com/examples/history)", README)
