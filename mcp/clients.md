# Public MCP client checks

Use this to confirm that a local client can start PullPrice over stdio and return the expected cards. You need Node.js and Python 3.10+ with SSL support. The last check downloads three public checklists. No API key, account or paid plan is required.

## Tested January 1, 2027

Both checks used macOS 27.2.1 on Apple silicon, Node.js 24.8.0, Python 3.13.12 and the [pinned public server](https://github.com/A5omics/pullprice-examples/tree/fe9e75210a4797a97fdecc8a9e609f2d2d5eb9bd/mcp) version 1.20.0.

| Client | SDK version | Listed tools | Calls verified |
|---|---|---:|---|
| Node.js configuration check | @modelcontextprotocol/sdk 1.32.3 | 7 | All three below |
| Python verification script | mcp 1.30.0 | 7 | All three below |

These checks cover SDK clients. Desktop hosts, other operating systems and the separate authenticated server have not been tested in this matrix.

## Reproduce from the repository root

Use a fresh checkout. The following commands use a macOS shell. Keep the generated configuration on your machine because it includes local paths.

```sh
cd mcp
npm ci --ignore-scripts
PULLPRICE_SYNTHETIC_CHECK=1 node public-config.mjs --verify
```

The Node command writes configuration to standard output and a price report to standard error. To run the Python check in the same directory, create a temporary virtual environment outside the checkout.

```sh
envdir="$(mktemp -d)"
python3.13 -m venv "$envdir"
"$envdir/bin/python" -m pip install 'mcp==1.30.0'
"$envdir/bin/python" -I verify_public.py
```

The Python command starts the same local Node server and prints product IDs. Neither command edits your agent settings.

| Tool | Input | Expected TCGplayer product IDs |
|---|---|---|
| matchJapanesePokemonIds | Cardmarket 557270 | 573596 |
| matchFabMarvelPair | MST001 | 551458, 543928 |
| lookupPublicCards | auto across three games | 517045, 630870, 551458, 516654 in that order |

If the first two calls pass but the last fails, check network access and [checklist availability](https://api.pull-price.com/status). If the IDs differ, inspect the set and finish before using a price. The checks deliberately avoid fixed dollar amounts because quotes change.

[Connect your client](README.md#connect-an-agent-over-stdio) · [See the complete guide](https://api.pull-price.com/agents)
