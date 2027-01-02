"""Offline checks for the terminal examples. No network, API key or Discord access."""
from pathlib import Path
import re
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parent
HOST = "https://api.pull-price.com"
QUERIES = {
    "curl.md": [
        "/v1/quotes?tcgplayer_ids=517045,630870&market_only=true&max_age_days=7",
        "/v1/history?tcgplayer_ids=517045,630870&days=30&observed_only=true",
    ],
    "set-coverage.md": ["/v1/quotes?tcgplayer_ids=711350,711349"],
}
PUBLIC = {
    "cost.md": "curl -q -fsS --max-time 20 'https://api.pull-price.com/v1/estimate?products=200&refreshes=31&days=365&mode=printing'",
    "README.md": "curl -q -fsS --max-time 20 https://api.pull-price.com/examples/history.json",
    "curl.md": "curl -q -fsS --max-time 20 'https://api.pull-price.com/prices/pokemon-151.csv' | grep '^517045,'",
    "one-piece-don.md": "curl -fsS 'https://api.pull-price.com/one-piece-don-cards?q=456059&format=json'",
}
TEMPLATE = r"""(
  printf 'PullPrice API key: ' >&2
  IFS= read -rs pullprice_input || exit 1
  printf '\n' >&2
  printf 'Authorization: Bearer %s\n' "$pullprice_input" | \
    curl -q -sS --max-time 20 -f -H @- 'URL'
)"""


class CurlExamples(unittest.TestCase):
    def test_reviewed_examples(self):
        for path in sorted(ROOT.glob("*.md")):
            text = path.read_text(encoding="utf-8")
            blocks = re.findall(r"^```(?:bash|sh)\n([\s\S]*?)\n```", text, re.M)
            found = [b for b in blocks if "curl " in b]
            public = [PUBLIC[path.name]] if path.name in PUBLIC else []
            private = [TEMPLATE.replace("URL", HOST + p) for p in QUERIES.get(path.name, [])]
            self.assertEqual(found, public + private, path.name)
            self.assertEqual(len(re.findall(r"^\s*curl\s", text, re.M)), len(found), path.name)
        for filename in set(PUBLIC) | set(QUERIES):
            self.assertTrue((ROOT / filename).is_file())

    def test_key_goes_to_stdin(self):
        shells = [shutil.which(s) for s in ("bash", "zsh") if shutil.which(s)]
        if not shells:
            self.skipTest("Requires Bash or Zsh")
        for shell in shells:
            for paths in QUERIES.values():
                for path in paths:
                    flags = ["-f"] if shell.endswith("zsh") else ["--noprofile", "--norc"]
                    code = "curl() { printf '%s\\n' \"$@\"; cat; }\n" + TEMPLATE.replace("URL", HOST + path)
                    result = subprocess.run([shell, *flags, "-c", code], input="fake-value\n",
                                            env={"PATH": "/usr/bin:/bin"}, text=True,
                                            capture_output=True, timeout=4, check=True)
                    self.assertNotIn("fake-value", result.stderr)
                    self.assertEqual(result.stdout.splitlines(), [
                        "-q", "-sS", "--max-time", "20", "-f", "-H", "@-", HOST + path,
                        "Authorization: Bearer fake-value",
                    ])


if __name__ == "__main__":
    unittest.main()
