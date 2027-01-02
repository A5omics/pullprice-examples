# PullPrice card price API examples for Python, Node.js and Google Sheets

<img align="right" width="56" height="56" src="pullprice.png" alt="PullPrice">

Compare **Pokémon and Magic price history** for two exact printings without an API key. [View the daily USD tables](https://api.pull-price.com/examples/history) or [open the JSON](https://api.pull-price.com/examples/history.json).

## Get 30 days of prices in one request

```sh
curl -q -fsS --max-time 20 https://api.pull-price.com/examples/history.json
```

Look for two entries in `data` with TCGplayer product IDs **517045** (Charizard ex) and **630870** (Cloud). Check each `printing`. The 30-day window can have gaps. Read the newest `history` point with `observed: true` and a non-null `avg` for a daily USD average. It can include asking prices.

<details>
<summary>Python 3.10+ · print the latest observed average for each card</summary>

```python
import json
from urllib.request import Request, urlopen

request = Request("https://api.pull-price.com/examples/history.json",
                  headers={"User-Agent": "PullPrice-Python-Example/1.0", "Accept": "application/json"})
with urlopen(request, timeout=20) as response:
    batch = json.load(response)
for card in batch["data"]:
    observed = (p for p in card["history"] if p["observed"] and p["avg"] is not None)
    point = max(observed, key=lambda p: p["date"], default=None)
    price = f'{point["date"]} USD {point["avg"]:.2f}' if point else "No observed average"
    print(card["tcgplayerProductId"], card["name"], card["printing"], price)
```

</details>

<details>
<summary>Node.js 20+ · save as history.mjs and run node history.mjs</summary>

```js
const response = await fetch("https://api.pull-price.com/examples/history.json", {
  signal: AbortSignal.timeout(20000)
})
if (!response.ok) throw new Error("History request failed: " + response.status)
const batch = await response.json()
for (const card of batch.data) {
  const point = card.history.filter(p => p.observed && p.avg != null)
    .sort((a, b) => b.date.localeCompare(a.date))[0]
  const price = point ? point.date + " USD " + point.avg.toFixed(2) : "No observed average"
  console.log(card.tcgplayerProductId, card.name, card.printing, price)
}
```

</details>

This sample uses two fixed products. [Get a Free key with both IDs selected](https://api.pull-price.com/signup?via=live-history) to try your own IDs on [the history endpoint](https://api.pull-price.com/docs#batch-history). For market-only quotes, use [the quotes endpoint](https://api.pull-price.com/docs#quotes).

[Python and Node.js](https://api.pull-price.com/clients) · [Google Sheets](#watch-targets-in-google-sheets) · [MCP and coding agents](#use-pullprice-with-a-coding-agent) · [More examples by task](#more-examples-by-task)

## Try a price lookup without a key

[Start with curl](curl.md) to find Charizard ex in a public checklist, then compare two market quotes and fetch 30 days of price history. No SDK required.

Use Python 3.10 or newer. This example uses the standard library and public set checklists.

```sh
git clone --depth 1 https://github.com/A5omics/pullprice-examples.git
cd pullprice-examples
python3 quickstart.py --products 517045 630870
```

Check Charizard ex (Pokémon 151) and Cloud (Magic Final Fantasy). Compare each printing and UTC date before using a quote. A missing market price stays blank. [Preview both histories](https://api.pull-price.com/try?via=github&product=517045&compare=630870#selected-api) or [get a free API key](https://api.pull-price.com/signup?via=github) for the full catalog.

**[Price a Magic Foundations deck](deck.md).** Try 60 cards without a key. Pick a Plains printing to see how the priced fraction changes.

**[Download a market CSV without Python](https://api.pull-price.com/examples#spreadsheet).** Paste product IDs and quantities, preview two products without a key or export up to 500 with a free key. [Compare request counts](inventory-500.md#export-from-the-browser).

[Price a spreadsheet without reformatting columns](spreadsheet-import.md). Merge duplicate product links and IDs, preserve finishes and preview 14 copies without a key.

**Value a sample CSV offline.** After cloning, run `python3 market_coverage.py --sample`. It prices 14 of 15 copies from a dated export and explains the missing value. [See the sample and try your own local CSV](sample-inventory.md).

**Prefer Postman?** Import [PullPrice.postman_collection.json](PullPrice.postman_collection.json) and run the Public folder. Check service health, data status, the Pokémon 151 CSV and the two-card history response. The last request checks exact finishes and distinguishes observed prices from carried values. For repeat lookups, set `PULLPRICE_KEY` in a private local environment and verify `baseUrl` is `https://api.pull-price.com`. Run the authenticated folder with `productId` set to `517045`. It uses two API requests. Keep keys out of shared files.

## More ways to build

[Compare Python and Node.js price history](https://api.pull-price.com/clients) with two downloadable scripts that report the same fields for Charizard ex and Cloud.

Published by [PullPrice](https://pull-price.com/about). [API documentation](https://api.pull-price.com/docs) · [API support](https://api.pull-price.com/docs#support) · [Catalog help](https://pull-price.com/support)

**[Install PullPrice Public in Claude Code](mcp/README.md#install-pullprice-public-in-claude-code)** and compare dated Pokémon, Magic and Flesh and Blood quotes without an API key.

[Install the PullPrice MCP desktop bundle](mcp/bundle/) for card search, market quotes and price history. Try the usage estimate without a key.

[Import a Pokémon market price into n8n](n8n/README.md) using a public checklist. Check the exact printing and UTC date without a key.

[Check market coverage by set](set-coverage.md) across 3,636 sets in 54 games. Search offline by name, set code or minimum coverage with [Python](set_index.py) or [Public MCP](mcp/#search-market-coverage-by-set).

**[Build a two-card chart in Node.js](chart.md).** Resolve two printings, reuse cached history and graph observed prices. Run `node chart.mjs --sample` offline after cloning.

[Build a private Discord price bot](discord-bot/README.md) in Python. Test a dated market quote before connecting a server. [Compare daily Riftbound prices](discord-bot/README.md#daily-riftbound-prices-for-a-discord-bot) for 28 Radiance printings in one request.

[Compare PullPrice and TCGCSV](feed-check.md) on 11 printings. Check file dates, market prices and observed low asks separately.

[Check API response times by region](benchmark.md) for search, quotes, two-card batches and 30-day history. Inspect the sample offline or run eight calls on Free.

[Node.js SDK with TypeScript types](javascript/) · [Python SDK](python-client.md) · [Shopify price section](shopify/) · [Public MCP server](mcp/)

**Budget a daily refresh.** [Try a 500-product inventory](inventory-500.md) with five quote batches, one plan check and a row-by-row explanation of exclusions.

**Have a CSV?** [Price a Pokémon, Magic or Flesh and Blood inventory without a key](sample-inventory.md). Try five products, check the finishes and see which copies count toward the USD subtotal.

**Install with pip** · [Look up TCGplayer product IDs in Python](python-client.md). Run `pullprice sample` without a key, then use the same IDs for batch quotes and history.

**Try it in your browser** · [Open the Pokémon price history notebook in Google Colab](https://colab.research.google.com/github/A5omics/pullprice-examples/blob/main/pokemon-price-history.ipynb) or [view the chart on GitHub](pokemon-price-history.ipynb). Compare two Dodrio 085/165 printings over 30 days, then refresh both market quotes. No clone or PullPrice key required. The chart uses a dated snapshot. Only the quote cell fetches current data.

[Check One Piece and Yu-Gi-Oh! card prices with Node.js](card-link.md#check-one-piece-and-yu-gi-oh-market-prices) without a key or packages.

[Compare up to ten PullPrice card links in one MCP price report](mcp/#compare-prices-from-card-links). [Find a card by its PullPrice browser title](mcp/#find-a-card-by-browser-title) with a local MCP agent or [compare up to ten card titles and IDs in one price report](mcp/#check-prices-from-copied-page-titles) without an API key.

**Flesh and Blood** · [Identify Normal and Marvel cards by collector number with MCP](mcp/#find-flesh-and-blood-marvel-pairs). [Compare Normal and Marvel Cold Foil price history in Python](flesh-and-blood-history.md). Look up 133 pairs by collector number or TCGplayer ID, then try the offline Nuu MST001 example.

**Importing a catalog?** [Export 30 days of TCGCSV price history in Node.js](tcgcsv-history.md) using the offline Dodrio sample. [Preview price history from TCGCSV or Lorcast](integrations.md#preview-price-history-from-a-tcgcsv-or-lorcast-file) with a local JSON file and Node.js. Choose two rows to compare before requesting an API key.

## Compare Pokémon card prices from the command line

Compare two Pokémon cards with the same name and collector number. [Open both Gardevoir ex printings in your browser](https://api.pull-price.com/try?via=github&product=518689&compare=487951) or run this with Git and Python 3.10+. The first lookup needs no key or third-party packages.

```sh
git clone --depth 1 https://github.com/A5omics/pullprice-examples.git
cd pullprice-examples
python3 quickstart.py --products 518689 487951
```

Check `products` in order. **518689** is the Prize Pack printing and **487951** is Scarlet & Violet. Both are **086/198**. Read `marketUsdCents` only for `quoted` results and check the quote date. A missing price stays blank.

Open `history.signup` to get a free key with both cards selected. Python 3.9 can open the same signup link, but only Python 3.10+ returns a history command. With Python 3.10+, [run the 30-day history command](#get-30-days-of-price-history-for-your-selection). For three to ten IDs the signup form opens without a selection and `history.command` keeps the full list.

[Make a cited three-game price report with MCP](mcp/#make-a-cited-pokémon-magic-and-flesh-and-blood-price-report) · [Connect an agent and check four card IDs with MCP](mcp/#connect-an-agent-over-stdio) · [Check a TCGCSV or Lorcast import offline](integrations.md#check-product-ids-and-printings-offline) · [Check up to ten IDs across Pokémon, Magic and Flesh and Blood with MCP](mcp/#compare-pokémon-magic-and-flesh-and-blood-prices-without-a-key) · [Paste a TCGplayer link](#check-a-tcgplayer-product-url-with-python) · [Search by name](#find-a-card-by-name-and-compare-tcgplayer-ids-across-sets) · [Check a collector number](#check-a-card-price-by-collector-number) · [Set up an MCP agent](mcp/#start-with-a-public-lookup) · [API docs](https://api.pull-price.com/docs?via=github)

## Check a TCGplayer product URL with Python

Paste a direct HTTPS product link into `--products`. You can mix up to ten distinct links and numeric IDs from the [seven public sets](#look-up-a-card-price-without-an-api-key). This example compares Pokémon 151 Charizard ex with Magic Final Fantasy Cloud.

```sh
python3 quickstart.py --products https://www.tcgplayer.com/product/517045 630870
```

The script extracts the ID locally and downloads only the matching PullPrice checklists. Use a clean link without tracking parameters. Verify the returned name, set and printing. A link filtered by condition, language or finish still identifies only a product. A market quote does not establish the cost of a specific listing.

[Preview the same two histories](https://api.pull-price.com/try?via=github&product=517045&compare=630870) or run the returned `history.command` with a local key. For PullPrice card pages use `--links` below.

If any ID falls outside the seven sets, the command exits with status 1 before downloading prices. Read `outsideProductIds` in the JSON on standard error. A sample miss says nothing about full catalog coverage.

**Missing a price or printing?** [Review a TCGplayer list before saving](product-inventory.md#review-missing-products-and-finishes) or keep only confirmed printings in one request. Old prices stay blank.

**Save a mixed list for repeat lookups.** [Convert up to 100 TCGplayer IDs into a local inventory](product-inventory.md) in one request. The sample quickstart prints the command in `api.inventory` when a product falls outside the seven sets.

**Check all IDs in the full catalog.** Try `python3 quickstart.py --products 517045 724662 630870`. Open `api.signup` and set `PULLPRICE_KEY` locally. With Python 3.10+, copy `api.prices` for USD market quotes up to seven days old or `api.history` for up to 30 days of observations. For more than two IDs, history checks your plan and remaining requests before fetching batches. Both commands keep every ID in input order, including the ones in the sample. Check the set and printing in the [finder](https://api.pull-price.com/find) before using a price. Leave missing prices blank.

For one or two products, `api.signup` opens the selected products in the preview. For three to ten, signup opens without preselected cards. The commands still include the entire list.

## Get a market price from a PullPrice card link

Paste one or two card URLs into [quickstart.py](quickstart.py) from the repository root. Python 3.10+ uses only the standard library. No account or API key is needed for this check.

```sh
python3 quickstart.py --links \
  https://pull-price.com/cards/pokemon/prize-pack-series-cards-22880/dodrio-085-165-cosmos-holo-085-165 \
  https://pull-price.com/cards/pokemon/mew-23237/dodrio-085-165
```

Both cards say **Dodrio 085/165**. The Prize Pack Cosmos Holo is product **565454**. The 151 card is **516654**. Check the set and finish before valuing your copy. [Open their history comparison](https://api.pull-price.com/try?via=github&product=565454&compare=516654).

For an agent, use the products in input order. Cite each `card` and `source` with `printing` and `asOf`. Divide `marketUsdCents` by 100 only for `status: quoted`. Leave missing values blank. If either page disagrees with the checklist on its URL, product, number or finish, the command stops without a partial comparison.

Keyless checklist prices cover Pokémon Prize Pack Series, 151 and Scarlet & Violet, Magic Final Fantasy and Foundations, and Flesh and Blood Part the Mistveil and Welcome to Rathe. Try [Cloud](https://pull-price.com/cards/magic/fin-24219/cloud-midgar-mercenary-10) or [Nuu](https://pull-price.com/cards/flesh-blood-tcg/mst-23476/nuu-alluring-desire-mst001). For other sets, [keep both cards in the comparison](card-link.md#keep-both-cards-outside-the-sample-sets). If either is outside the sample, use `cards` to check identity and `preview` to see availability. The result contains no checklist prices for that pair.

If a printing cannot be confirmed, [check which link needs attention](card-link.md#what-if-a-card-has-no-confirmed-finish). For ongoing tracking, open the returned `api.signup` link with your selection intact. Set `PULLPRICE_KEY` locally and run the command in `api.prices` or `api.history` for those exact printings.

## Check a card price by collector number

From the repository root, run [quickstart.py](quickstart.py) with Python 3.10 or later. No API key or package installation required.

```sh
python3 quickstart.py 086/198
```

If you know the set, request only its checklist. These two commands select different Gardevoir ex printings.

```sh
python3 quickstart.py 086/198 --set pokemon-prize-pack-series
python3 quickstart.py --name "Gardevoir ex #086/198" --set pokemon-scarlet-violet
```

With one exact match in that set, open `history.signup` to preview the selected product or use `history.command` with a local API key. If multiple treatments match, check the artwork and choose a product ID with `--products`. A miss stays within the requested set, including any leading-zero suggestions.

Both Pokémon cards say **Gardevoir ex 086/198** and both are Holofoil. Check the set logo before using a price.

| Set | TCGplayer ID | USD market on Dec 30, 2026 |
| --- | ---: | ---: |
| [Prize Pack Series](https://api.pull-price.com/try?via=github&product=518689) | 518689 | $2.69 |
| [Scarlet & Violet](https://api.pull-price.com/try?via=github&product=487951) | 487951 | $0.64 |

The command reads current data, so your prices may differ. Each JSON result includes the set, printing, source and date. Use `marketUsdCents` only when `status` is `quoted`. Missing prices, listings, unknown finishes and quotes older than seven days return null. For exactly two products, open `comparisonPreview` to check both histories.

Try Magic with a title filter or compare the two Flesh and Blood treatments of Nuu.

```sh
python3 quickstart.py 10 --name Cloud
python3 quickstart.py MST001
```

The [seven-set directory](mcp/public-directory.json) is searched locally. Keep leading zeros. Only matching set names go to PullPrice, once per checklist. If a download fails or a product identity changes, the command exits with an error and prints no partial prices. Zero matches just means the sample has no match. [Search the full catalog](https://api.pull-price.com/find) for other cards.

**Building an app?** [Get a free key](https://api.pull-price.com/signup?via=github), then [refresh up to 100 confirmed IDs](#refresh-trading-card-prices-in-one-python-request) or [chart price history](#get-card-price-history-with-python). Use public CSVs for occasional checks.

## Find a card by name and compare TCGplayer IDs across sets

Have a name and a number copied from a card? Try either search without an API key.

```sh
python3 quickstart.py --name "Dodrio 085/165"
python3 quickstart.py --name "Nuu MST001"
```

Read both `candidates` and `numberSuggestions`. Only the Prize Pack Dodrio title contains 085/165, so the Pokémon 151 card appears as a suggestion. Nuu has two treatments under MST001. Confirm the artwork and set before selecting an ID. [Compare both Dodrio printings](https://api.pull-price.com/try?via=github&product=565454&compare=516654) or [both Nuu treatments](https://api.pull-price.com/try?via=github&product=543928&compare=551458).

`matches` and `setCounts` count title hits only in these searches. Suggestions stay separate, never fetch prices and respect `--set`. If you import `quickstart.compare`, it reuses the bundled directory in memory until Python exits. Restart after changing the directory. Checklist prices are fetched on demand.

### Find a Pokémon card by name and partial collector number

If you know only the digits before the slash, try these offline searches.

```sh
python3 quickstart.py --name "Charizard #199"
python3 quickstart.py --name "Dodrio #85"
python3 quickstart.py --name "Dodrio #85" --set pokemon-151
```

When there is no exact match, check `numberSuggestions` even if `matches` is zero. Charizard ex 199/165 is product **517045**. Dodrio 085/165 appears in two sets with different IDs. Confirm the set, full number and artwork before requesting prices. For the [151 Charizard ex](https://api.pull-price.com/try?via=github&product=517045), run `python3 quickstart.py --products 517045` and check the returned finish and date.

### Browse matches by name

Search the local directory by name first. Each page lists up to 20 candidates without prices. You can narrow the results by set or add the printed number once you know it.

```sh
python3 quickstart.py --name "Gardevoir ex"
python3 quickstart.py --name "Gardevoir ex #86/198"
```

The second search has zero exact matches. Check `numberSuggestions` for the two cards printed as **086/198**. Suggestions stay offline. Confirm the number and set before requesting prices. An exact number with a name, such as `--name "Gardevoir ex #086/198"`, loads current checklists.

```sh
python3 quickstart.py --products 518689 487951
python3 quickstart.py --products 517045 630870 551458
```

The second list checks Charizard ex, Cloud and Nuu together. Supply up to ten distinct IDs from the seven sets. The script downloads each selected set once, with at most two downloads at a time. It verifies titles and collector numbers and returns products in your input order. If any checklist fails or the UTC date changes during a download, rerun the command to get a consistent result. An unknown ID stops the whole lookup before any download. For larger lists, [refresh up to 100 IDs with one API request](#refresh-trading-card-prices-in-one-python-request).

### Search by set and page through the matches

An **Energy** search spans Pokémon and Flesh and Blood. The first 20 matches in this directory all belong to Prize Pack Series. Use `setCounts` to jump directly to Pokémon 151 or Welcome to Rathe. For Magic, the second Foundations page includes two **Dog // Beast** tokens. Check the number on both faces.

```sh
python3 quickstart.py --name Energy
python3 quickstart.py --name Energy --set pokemon-151
python3 quickstart.py --name Energy --set fab-welcome-to-rathe
python3 quickstart.py --name Token --set mtg-foundations --page 2
```

For an agent, keep the name and set fixed and follow `nextPage` until it is `null`. Start at page 1 when changing the set. `matches` counts all rows in the current selection. `setCounts` counts all matching sets before filtering. Use `--page` only for name searches without a collector number. You can also use `--set` with an exact collector number.

Compare Energy Sticker **159/165**, Dog // Beast **29 // 33** and Energy Potion **WTR170** with the live checklists after confirming the cards.

```sh
python3 quickstart.py --products 516721 594400 225250
```

Check the printing, quote status and date before using any price. The returned `history.command` preserves all three selections for the authenticated request.

### Get 30 days of price history for your selection

Check that `python3 --version` reports Python 3.10 or later. After a successful `--products` lookup, copy `history.command` from the JSON. It uses only the IDs you selected. Open the returned `history.signup` link to get a free key and set `PULLPRICE_KEY` in your local environment. For the two Gardevoir cards, run the following from the same directory.

```sh
python3 pullprice.py --history 30 --observed-only 518689 487951
```

This pair uses one Free request before retries. Larger lists trigger a plan check and may need multiple requests. Leave gaps blank. Daily averages may include listings and can differ from the current market price.

## Look up a card price without an API key

Run [public_prices.py](public_prices.py) with Python 3.10 or later. It needs no packages. Each command downloads one public set CSV and matches your search locally. Try one of these seven sets.

```sh
python3 public_prices.py pokemon-151 199/165
python3 public_prices.py pokemon-scarlet-violet 086/198
python3 public_prices.py pokemon-prize-pack-series 019/189
python3 public_prices.py mtg-final-fantasy 10
python3 public_prices.py mtg-foundations 227
python3 public_prices.py fab-part-the-mistveil MST001
python3 public_prices.py fab-welcome-to-rathe WTR000
```

**Have several TCGplayer IDs in one set?** Compare the Marvel and regular versions of Nuu with one checklist download. Pass up to ten distinct IDs. The reader validates the entire file once, returns matches in request order and lists absent IDs in `missingProductIds`. A matched product can still have a blank price.

```sh
python3 public_prices.py fab-part-the-mistveil --products 543928 551458
```

**Already know the name and number?** Use both to check a live price. The name can be partial. The number after `#` must match exactly, including leading zeros. The first example narrows Final Fantasy #10 to Cloud. The second keeps both Nuu printings.

```sh
python3 public_prices.py mtg-final-fantasy --name "Cloud #10"
python3 public_prices.py fab-part-the-mistveil --name "Nuu #MST001"
```

**Check every match.** Final Fantasy #10 includes both Cloud and a game code card. MST001 includes Nuu and the Marvel treatment. Match the name, artwork and printing to your copy. Keep leading zeros and quote numbers with spaces, such as `"WTR001 // WTR003"`. If the card has no collector number, search by part of its name. Use a product ID to check one result. Only the set is sent to PullPrice.

```sh
python3 public_prices.py pokemon-151 --name "151 Booster Pack"
python3 public_prices.py pokemon-151 --product 517267
python3 public_prices.py mtg-final-fantasy --name "Cloud, Midgar Mercenary"
```

Use [the web finder](https://api.pull-price.com/find) for cards outside these seven sets.

For an agent, ask “Run the MST001 example. Show all products with their card links, printing, date and market USD. Ask me which copy I own before calculating anything.”

Use `marketUsdCents` only for `quoted` results. Divide by 100 for USD. The guide shows one finish per product. Asking prices, unknown finishes, missing prices and market quotes older than seven days return null. A successful lookup with zero matches differs from a failed download, which exits with an error.

Open the matching `preview` link for a history example. For other sets or scheduled refreshes, [get a free key](https://api.pull-price.com/signup?via=github) and [batch your confirmed product IDs](#refresh-trading-card-prices-in-one-python-request). Use the public guides for occasional lookups.

## More examples by task

[Look up Magic split cards and single-letter Pokémon names](#magic-split-card-prices-and-pokémon-single-letter-names-in-python) in Python. Try Fire // Ice, X and N, then inspect a [sample quote and price history](fire-ice-2026-12-30.json) without an account.

[Compare Magic retail prices by language and finish](card-link.md#compare-magic-retail-prices-by-language-and-finish) with Python or [ask an MCP agent](mcp/README.md#compare-magic-retail-prices-by-language-and-finish) to check two printed versions without a key.

[Export Pokémon TCG price history to CSV with Python](uuid-history.md#pokémon-tcg-batch-price-history-in-python) or [use the trading card price history MCP server](mcp/README.md#compare-two-pokémon-printings). Compare the same two Dodrio cards in one batch. [See the 60-row example](snapshots/dodrio-2026-12-30.csv) without a key.

[Check a card link for a current market price](#get-a-market-price-from-a-pullprice-card-link) with one Python command in seven public sets. [Get USD prices or history from card URLs](card-link.md#request-prices-or-history-directly-from-card-urls) across games in one Python command with a free API key. Try two Riftbound Yone foils without a key first.

[Check up to ten card URLs for market prices in a single MCP call](mcp/README.md#check-market-prices-from-card-urls-in-one-call) without an API key across games including One Piece and Yu-Gi-Oh!.

[Identify a card from a PullPrice search result with MCP](mcp/README.md#identify-a-card-from-a-pullprice-search-result) or [estimate market coverage by game](quote-coverage.md#estimate-coverage-for-your-game-mix) without an API key.

For other sets, [turn a card link into a quote or history request](mcp/README.md#get-a-market-quote-or-price-history-from-a-card-link). Try two Yu-Gi-Oh! cards without a key, then use one authenticated request for the pair.

[Get current prices by PullPrice UUID in Python](uuid-prices.md). Check up to 100 cards in one request and keep stale prices and listing asks out of your results.

**[Try two cards without signing up](https://api.pull-price.com/try?via=github)** · [Get a free key](https://api.pull-price.com/signup?via=github) · [API docs](https://api.pull-price.com/docs?via=github) · [Coverage and status](https://api.pull-price.com/v1/status)

**Know the card but not the set?** Run `node mcp/discover.mjs number 086/198` from this folder with Node.js 22.12+ alone. [Find the right printing across seven sets](mcp/#find-the-set-before-checking-a-price) by name, collector number or TCGplayer ID, then check its price. To narrow a search with both clues, try `node mcp/discover.mjs name "Cloud #10"`. The search runs offline. [See how agents handle Cloud 10, Nuu MST001 and Gardevoir ex 86/198](mcp/#search-without-a-number-sign). With exactly two matches, open the returned `comparisonPreview` to check both histories. [Try Gardevoir ex 086/198](https://api.pull-price.com/try?via=github&product=518689&compare=487951).

[Compare up to ten printings in one checklist download](mcp/#compare-multiple-printings-in-one-download) with the free MCP server. [Start with a TCGplayer product link](mcp/#look-up-a-tcgplayer-product-link-with-mcp) and verify the exact printing before quoting a price. [Try the free MCP card lookup](mcp/#look-up-real-card-prices-without-a-key) for Pokémon, Magic and Flesh and Blood. Ask for Charizard ex by collector number, compare two versions of Nuu or find Cloud by name. No signup required.

[Search long and split card names with MCP](mcp/#match-a-long-or-split-card-title) using an API key. Check a double-sided Magic token or a Star Wars Unlimited foil by full title and collector number before requesting a price.

[Try seven sets without a key](#look-up-a-card-price-without-an-api-key), [search for a card by name in Python](#find-a-card-by-name-and-get-its-price-in-python), [refresh up to 100 confirmed cards in one Python call](#refresh-trading-card-prices-in-one-python-request), chart price history, [compare inventory exports](#compare-two-inventory-exports-offline) or check a price target in Google Sheets. [Build a local SQLite price database](#import-card-prices-and-history-into-sqlite) for apps and agents.

[Estimate price coverage for your game mix](quote-coverage.md#estimate-coverage-for-your-game-mix) offline with Python. [Download the January 2, 2027 CSV](quote-coverage-2027-01-02.csv) for all 54 games. The seven-day market filter covered 96.39% of Pokémon product IDs, 94.84% of Magic and 83.51% of Flesh and Blood. [Break down missing prices](quote-coverage.md#see-why-prices-might-be-missing) by game and reason. [Measure your actual inventory](quote-coverage.md#measure-a-priced-inventory) by game, printing status and copies. [Diagnose every missing quote offline](quote-coverage.md#diagnose-missing-prices-offline) with a CSV export.

[Compare 14 Riftbound Radiance Signature and Overnumbered pairs](riftbound-radiance.md). Check the star on Yone and Kayn, resolve duplicate numbers and fetch both histories in one request.

[Find unnumbered One Piece DON!! cards by name, event or TCGplayer ID](one-piece-don.md). Compare two Nami foil cards in Node.js without a key, inspect the observed price CSV, then refresh your own selection.

[Compare Nami OP01-016 price history in Python](one-piece.md#compare-nami-op01-016-price-history-in-python). Match two Foil printings on shared observation dates. Try the offline Pokémon example first.

[Compare Trafalgar Law OP01-047 market prices without a key](one-piece.md#compare-two-market-prices-without-a-key). Run `node one-piece.mjs --compare OP01-047 453515 454571` to check the regular and parallel cards. Both are foil. The command keeps the two product IDs separate and links to their price histories.

[Find One Piece card variants by number](one-piece.md) offline. Match Luffy OP05-119 and Nami OP01-016 to the right artwork, then refresh the selected prices in one request.

[Turn a PullPrice link into a TCGplayer ID](card-link.md) and compare two Dodrio 085/165 printings in Node.js. [Resolve both links in an MCP agent](mcp/#identify-a-card-from-a-pullprice-link) without a key. Save the exact IDs and refresh both market prices in one API call.

[Price a collection in Node.js](inventory.md) with quantities, exact finishes and an explicit count of copies excluded from the market subtotal. Try four Pokémon cards in one request.

[Check 47 product identities before updating prices](printing-identity.md). Try a wrong finish offline, then check Magic collector numbers, Japanese and English Pokémon patterns and Flesh and Blood editions in one quote batch.

**Master Ball or Poké Ball?** [Find 1,653 Japanese Pokémon products by pattern, title or number](japanese-patterns.md) across Pokémon Card 151, Terastal Fest ex, Black Bolt and White Flare. [Compare Pikachu 025/165 without a key](https://api.pull-price.com/try?via=github&product=566726&compare=566573) or match daily prices by UTC date in Python.

[Match Japanese Pokémon IDs in MCP](mcp/README.md#match-japanese-pokémon-cardmarket-ids-to-tcgplayer-ids) offline, then check recorded price dates with Node.js.

[Match Japanese Pokémon TCGplayer and Cardmarket IDs](pokemon-japan.md#match-japanese-pokémon-tcgplayer-ids-to-cardmarket-ids) offline for 421 products in 116 sets. Compare a local EUR guide with up to 100 live USD market quotes in one Python request.

[Check Japanese Pokémon market prices and archived listings with Python](pokemon-japan.md#check-japanese-pokémon-market-prices-and-archived-listings-with-python). Get separate JSON fields for a recent market price, a seller’s asking price or a dated archive reference.

**Missing a Japanese Pokémon collector number?** [Search 367 singles across 24 sets by name](pokemon-japan.md#find-japanese-pokémon-cards-without-a-collector-number) offline. [Identify Japanese Pikachu, Eevee, Charmander and Switch by TCGplayer ID](pokemon-japan.md#which-japanese-pikachu-is-tcgplayer-product-609120). Try `python3 japanese_singles.py Dunsparce --exact` or [compare the two Dunsparce histories](https://api.pull-price.com/try?via=github&product=609124&compare=617272).

[Compare Japanese Pokémon prices for Hoopa, Pikachu and Latias](pokemon-japan.md) when similar catalog records have different product IDs. Run the market and history checks and see why a stale price stays blank.

[Compare two printings with Node.js](compare-printings.md) using tested pairs for Charizard ex, Gardevoir ex, Cloud, Llanowar Elves, Nuu and Welcome to Rathe. See how many days have an observed price before you chart a trend.

## Use PullPrice with a coding agent

[Read the PullPrice skill](skills/pullprice/SKILL.md) for Pokémon, Magic and Flesh and Blood price lookups. It pairs the exact printing with its TCGplayer product ID and keeps missing prices out of totals. For a project that uses Codex, copy the [pullprice folder](skills/pullprice) into the project's `.agents/skills/` directory. The [bundled Node.js command](skills/pullprice/scripts/pullprice.mjs) runs on Node.js 22.12+ without npm packages or an MCP server.

From this repository, estimate usage without signing in. With PULLPRICE_KEY configured locally, the second command lists both Nuu printings so you can choose one before requesting prices.

```sh
node skills/pullprice/scripts/pullprice.mjs estimate 10 30 90
node skills/pullprice/scripts/pullprice.mjs search Nuu --game flesh-blood-tcg --set mst-23476 --number MST001
```

Try this without an API key in a session with web access.

> Use $pullprice to estimate the monthly cost of checking 10 cards 30 times a month with 90 days of price history.

[Check the live estimate](https://api.pull-price.com/v1/estimate?products=10&refreshes=30&days=90) or [connect the read-only API](https://api.pull-price.com/agents). For a printing check, try “Use $pullprice to find Nuu MST001 in Flesh and Blood. Show me the variants before quoting a price.”

## Try the trading card MCP client

[Estimate your own batch history costs](mcp/#estimate-a-custom-workload) without a key. With a free key, [search by card name, game, set and collector number](mcp/#search-your-own-catalog), confirm a printing and get its dated USD market quote or up to 30 days of price history. [Refresh a watchlist in one request](mcp/#refresh-a-watchlist-in-one-request) after confirming the cards. [Calculate a same-day USD subtotal](mcp/#how-much-is-my-watchlist-worth-using-only-todays-prices) with explicit counts for excluded cards. The Node.js MCP example runs locally without an AI subscription.

## Magic split card prices and Pokémon single-letter names in Python

[Fire // Ice from Dominaria Remastered](https://pull-price.com/cards/magic/dmr-17670/fire-ice-215) is one card with two names. To get price history for collector number 215, keep the spaces and both slashes. Use `--exact` to match the whole title before the API divides results into pages.

[Open the sample JSON without a key](fire-ice-2026-12-30.json). On December 30, 2026 the Normal printing had a USD market quote of $0.25. Its 30-day history contained seven observed dates. The last observation was December 29. Keep dates without observations empty, even when a newer quote is available.

### Find the printing

Run from the repository root with Python 3.10 or later. [Get a free API key](https://api.pull-price.com/signup?via=github) and set `PULLPRICE_KEY` in your environment. The client uses the standard library.

~~~sh
python3 find_card.py "Fire // Ice" --exact --game magic --set dmr-17670 --number 215
python3 find_card.py X --exact --game magic
python3 find_card.py N --exact --game pokemon-japan
python3 find_card.py N --exact --game pokemon-japan --page 2
python3 find_card.py "Alice of Light // Alice of Shadow" --exact --game force-of-will --set bfa-1781 --number 'BFA-076/*'
~~~

For titles beginning with a hyphen, put the title last after `--`, as in `python3 find_card.py --exact --game force-of-will -- "-(R/10)LN(R/10) = 1/E (Full Art)"`.

Preserve punctuation in the catalog title. For example, try `python3 find_card.py "Pikari @Ignister" --exact --game yugioh`. For [the same search in an agent](mcp/README.md#search-by-full-title-before-pagination), use connector v1.5.0 or later.

A title can match several printings. In the December 30 sample, Magic’s **X** matched both [Unstable](https://pull-price.com/cards/magic/ust-2092/x-137) and [The List Reprints](https://pull-price.com/cards/magic/list-2715/x-137-216). Japanese Pokémon **N** matched eight cards across two pages. Check `total` and `nextPage`. Confirm the set, collector number and card URL before choosing an ID.

### Get the market quote and 30 days of observed history

For Fire // Ice, confirm the returned ID matches the one below. Each command rechecks the printing in one search request and uses one more request for the quote or history. Check the returned finish before comparing prices.

~~~sh
python3 find_card.py "Fire // Ice" --exact --game magic --set dmr-17670 --number 215 --id 23da1726-eb2e-47af-8466-090d53581348
python3 find_card.py "Fire // Ice" --exact --game magic --set dmr-17670 --number 215 --id 23da1726-eb2e-47af-8466-090d53581348 --days 30
~~~

In Python, pass `exact=True` to `find_card.search` or `find_card.lookup`. For direct HTTP calls, send `exact_name` instead of `q` to [GET /v1/search](https://api.pull-price.com/docs#cards). Matching ignores case. Include punctuation and variant labels. The separate `--exact-title` option filters the current page of a broader search locally and is case-sensitive.

For a collection, [request price history in batches](uuid-history.md) after confirming each printing. For an agent, [run the same title searches with MCP](mcp/README.md#search-by-full-title-before-pagination).

## Find a card by name and get its price in Python

Start with a name and game. From this repository's root, use Python 3.10 or later with [find_card.py](find_card.py) and [pullprice.py](pullprice.py) in the same directory. No packages are required. [Get a free key](https://api.pull-price.com/signup?via=github) and set `PULLPRICE_KEY` in your environment. Keep it out of commands, prompts and source control.

~~~sh
python3 find_card.py Charizard --game pokemon
python3 find_card.py Charizard --game pokemon --page 2
python3 find_card.py "Charizard ex" --game pokemon --set mew-23237 --number 199/165
python3 find_card.py Cloud --game magic --set fin-24219 --number 10
python3 find_card.py Nuu --game flesh-blood-tcg --set mst-23476 --number MST001
~~~

Each search makes one request before retries and returns up to five candidates. Follow `nextPage` or narrow the search with a set and collector number. After page 20 narrow the filters. Check the name, set, number, rarity and card link. For example, Nuu and its Marvel variant both have number MST001. Select the PullPrice `id` of a record with a numeric `tcgplayerProductId`.

If the Charizard ex search above shows the following ID for the printing you want, repeat the same filters and page with that ID. The first command requests a current market quote. The second returns dated observations for a chart.

~~~sh
python3 find_card.py "Charizard ex" --game pokemon --set mew-23237 --number 199/165 --id b1b6bda2-caae-44bb-82c8-36b77d75905f
python3 find_card.py "Charizard ex" --game pokemon --set mew-23237 --number 199/165 --id b1b6bda2-caae-44bb-82c8-36b77d75905f --days 30
~~~

Each confirmed lookup rechecks the search page and makes one additional request if the selection is available. Only `quoted` results carry a current USD market price from the last seven days. Verify `printing` and `asOf`. If a shared product resolves to another card, `printing_mismatch` withholds the price or points.

History returns observed daily averages, oldest first. These can include asks. Leave gaps blank. With `--days 90`, compare `requestedDays` with `days`. Free returns up to 30 days and [Hobby](https://api.pull-price.com/signup?plan=hobby&via=github) or higher supports up to 90. A 30-day window can contain fewer than 30 points. Running these examples never changes your subscription.

~~~python
from find_card import search, lookup

results = search("Nuu", "flesh-blood-tcg", number="MST001")
for card in results["data"]:
    print(card["id"], card["name"], card["rarity"], card["url"])

# After checking a card, pass its ID and the same search filters.
def quote_nuu(confirmed_id):
    return lookup("Nuu", "flesh-blood-tcg", number="MST001", card_id=confirmed_id)
~~~

### Match special collector numbers and alternate art

Quote the number in your shell. The Python client sends literal punctuation in the number to PullPrice. The optional `--exact-title` filter runs locally on each page before it accepts a card ID.

```sh
python3 find_card.py "Godzilla(1995)" --game godzilla-card-game --set esd04-24950 --number 'ESD04-005+'
python3 find_card.py "Alice of Light" --game force-of-will --set bfa-1781 --number 'BFA-076/*'
python3 find_card.py "Alice of Light" --game force-of-will --set bfa-1781 --number 'BFA-076/*' --exact-title "Alice of Light // Alice of Shadow"
```

The last two commands use a number shared by the standard and Full Art printings. With `--exact-title`, `candidateTotal` counts results before title filtering. Follow `nextPage` even if the current page is empty. Keep the same filters and page when confirming a UUID with `--id`.

Run `python3 -m unittest test_find_card test_extended_numbers` for offline checks.

## Refresh trading card prices in one Python request

Once you have confirmed your printings, use [quote_watch.py](quote_watch.py) with [pullprice.py](pullprice.py) in the same folder. Python 3.10 or newer needs no packages. Set `PULLPRICE_KEY` locally with a [free key](https://api.pull-price.com/signup?via=github). Run the two-refresh example with `python3 quote_watch.py`, or reuse the same watcher in your app.

```python
from quote_watch import QuoteWatch

watch = QuoteWatch([
    (551458, "68c81f5d-d6ae-465b-930a-6d7f7bc9baf2", "Normal"),
    (543928, "0c55c913-ca8e-4f1a-a552-fc1a89059cb0", "Cold Foil"),
], max_age_days=7)

def refresh_prices():
    result = watch.refresh()
    for row in result["data"]:
        if row["status"] == "quoted":
            print(row["printing"], row["price"], row["asOf"], row["change"])
        else:
            print(row["tcgplayerProductId"], row["status"])

refresh_prices()
```

Both Nuu cards above have number MST001. On December 29, 2026 the Normal card returned $0.31 and the Marvel Cold Foil returned $93.48, both dated December 28. Two separate confirmed `find_card.lookup` calls used four requests. Refreshing both confirmed selections together returned the same prices and dates in one. A repeat request returned HTTP 304 with no response body.

- Save the numeric TCGplayer product ID, PullPrice card UUID and exact headline printing from a confirmed lookup. You can supply 1–100 distinct pairs in input order. For several finishes of one product, use the [exact finish tool](#price-foil-and-reverse-holo-cards-by-exact-finish).
- Use a separate watcher per account. Call `refresh_prices()` again on the same instance when needed. Each refresh uses one authorized quotes request before retries, even on a [304 response](https://api.pull-price.com/docs#conditional). The watcher keeps one response in memory. A failed request raises an error and never returns the saved price as a fresh result.
- A requested cutoff of 0 means today in UTC. Only qualifying USD market prices count. A different card or printing, an ask or an expired price has no usable value. Check the status before displaying a price.
- `change` is the USD difference per copy between consecutive successful refreshes. It stays blank on the first check or if either result lacked a qualifying price. Zero means both prices matched. For a dated trend, use daily history below.

## Get card price history with Python

Already store PullPrice card UUIDs? [Check current prices](uuid-prices.md) or [batch card history by UUID](uuid-history.md) in Python. Refresh ten cards in six requests on Free or two on Hobby, including the plan check. Import a saved inventory to catch changed finishes.

Save [pullprice.py](https://api.pull-price.com/examples/pullprice.py) and set `PULLPRICE_KEY` on your server. Use Python 3.10 or later. The [examples page](https://api.pull-price.com/examples#python) lets you preview Charizard ex and Cloud without a key.

```sh
python3 pullprice.py --history 90 517045 630870
python3 pullprice.py --history 30 --observed-only 551458
```

The command prints one JSON object per distinct product, in input order. Each chart has a list of `points`, oldest first. A point's USD value is a decimal string or null in the command output. The Python function returns `Decimal` values or `None`.

```python
from pullprice import get_history

for card in get_history([517045, 630870], days=30):
    print(card["tcgplayerProductId"], card["status"])
    for point in card["points"]:
        print(point["date"], point["usd"], point["observed"])

def sync(last_saved_date):
    return get_history([517045, 630870], since=last_saved_date, observed_only=True)
```

Pass your last saved UTC date as `YYYY-MM-DD` with `--since` or `since`. It is included within the requested window. Replace matching rows by product, printing and date. An empty list can mean there are no new observations. Only `unknown_product` indicates an ID missing from the catalog. Keep `reference_only` and `regional_only` values separate from current USD prices. Observed prices can include asks. A false observation flag means a carried price. [Why are there fewer observations than days?](mcp/#why-are-there-fewer-observations-than-days) Unchanged values can carry forward, so counting observations cannot measure feed uptime.

Both chart clients use one request for one or two distinct products, before retries. Free returns up to 30 days, and paid plans return up to 90 per batch. For larger lists, the clients check your plan and remaining quota once before making history requests. A missing or inconsistent batch stops the run. Test the Python examples offline with `python3 -m unittest test_history test_quotes`.

### Check retail prices when a Magic card has no market quote

Try these two Japanese alternate art cards with either client. Each command uses one request before retries. Both work with a [free key](https://api.pull-price.com/signup?via=github).

```sh
python3 pullprice.py --history 30 107019 189034
node tracker.mjs 107019 189034
```

On December 29, 2026 both Jace Beleren and Nahiri, Storm of Stone returned `retail_only`. Read the store, finish and USD price from `retailReference.prices` and the date from `retailReference.asOf`. A retail price belongs to that finish and store. Leave `market.price` and missing chart values blank. A card with both a regional trend and retail prices has status `regional_only` and keeps both objects. [See how the sources are matched](https://api.pull-price.com/docs#retail).

Each history result includes `requestedDays`, `days` and `windowLimited`. If you request 90 days on Free, expect 90, 30 and true. Use `days` for the returned window. Only count points where `observed` is true and `usd` is present. A 30-day window can contain fewer than 30 recorded prices.

## Resume a bulk card or price export

Use [bulk_export.py](bulk_export.py) with Python 3.10 or later and a [Business key](https://api.pull-price.com/signup?plan=business&via=github). Store the key in the server environment as `PULLPRICE_KEY`. For a short list, use [card lookups](https://api.pull-price.com/docs#cards) on any plan.

```sh
python3 bulk_export.py cards magic-cards --game magic --page-size 1000
python3 bulk_export.py prices pokemon-prices --game pokemon --updated-since 2026-12-01 --page-size 50
```

Each command downloads one page. Run it again to continue or add `--max-pages 10` for up to ten requests per run. Use one writer per directory. A completed page becomes a numbered folder containing `rows.ndjson` and `page.json`. Interrupted pages never advance the checkpoint. If you change the game, date or export type, start a new directory.

- `cards` exports one row per card, including `card_id` and nullable `current_price_cents` in USD cents. Its date filter selects catalog records refreshed on or after the UTC date, including unchanged prices.
- `prices` exports raw USD observations, sorted by card, printing and date. The inclusive filter applies to `price_date`. Read `avg_price` and `min_price` as decimal USD strings when present. Missing observations stay missing.
- Page size counts cards scanned. One card can have many price rows. An empty price page can still have a continuation token. The downloader checks the terminal line and resumes with the same filters.

The API reads current data as you go. To catch updates during a long run, refresh overlapping dates in a fresh directory and deduplicate by card, printing, source and price date. See the [export guide](https://api.pull-price.com/docs#bulk) for the NDJSON protocol.

## Import card prices and history into SQLite

Use [bulk_export.py](bulk_export.py) with a [Business key](https://api.pull-price.com/signup?plan=business&via=github) in `PULLPRICE_KEY` to download Magic cards and recent raw prices. Each command uses up to ten API requests per run. Repeat any command that prints `Paused` until both downloads finish. Large catalogs can take many runs.

```sh
python3 bulk_export.py cards magic-cards --game magic --page-size 1000 --max-pages 10
python3 bulk_export.py prices magic-prices --game magic --updated-since 2026-12-01 --page-size 250 --max-pages 10
```

Keep [export_sqlite.py](export_sqlite.py) beside the downloader. The import runs offline with Python 3.10+ and SQLite 3.24+. Use a dedicated database and leave the download folders unchanged during import.

```sh
python3 export_sqlite.py pullprice.db magic-cards magic-prices
```

For an app or agent, keep the API key in the download job. Give the lookup process read-only access to the local database. This Python example returns the latest ten observations for a card ID from the cards export.

```python
import sqlite3
from contextlib import closing

def recent_prices(card_id):
    with closing(sqlite3.connect("file:pullprice.db?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        rows = db.execute("""
            SELECT c.name, c.set_code, c.collector_number, p.printing,
                   p.price_date, p.source, p.avg_price, p.min_price
            FROM prices p JOIN cards c ON c.card_id = p.card_id AND c.game_code = p.game_code
            WHERE p.card_id = ?
            ORDER BY p.price_date DESC, p.printing, p.source LIMIT 10
        """, (card_id,))
        return [dict(row) for row in rows]
```

Return the printing, source and observation date with each price. History stores exact decimal USD strings. Current card prices use integer cents. Missing values and gaps mean unknown. An empty result can also mean the card is outside your downloads.

To refresh, download overlapping dates to new folders and import oldest first. Later rows replace matching cards or observations with the same card, printing, lane, source and date. A failed import rolls back all folders in that command. Imports retain rows absent from later exports. To remove discontinued rows, rebuild a fresh database from complete current exports.

## Look up current card prices with Python

Choose a printing in [Pokémon 151](https://api.pull-price.com/prices/pokemon-151#starter), [Magic: The Gathering — FINAL FANTASY](https://api.pull-price.com/prices/mtg-final-fantasy#starter) or [Flesh and Blood — Part the Mistveil](https://api.pull-price.com/prices/fab-part-the-mistveil#starter). The number in a TCGplayer product URL identifies the product. Different versions of a card can share a collector number.

Save [pullprice.py](pullprice.py) beside your script. Use Python 3.10 or later and set `PULLPRICE_KEY` in your server environment. Keep the key out of browser code, logs and source control. No packages to install.

### Find a TCGplayer product ID by set and collector number

For a list of cards, [convert a CSV of collector numbers to product IDs](#convert-set-and-collector-numbers-to-tcgplayer-product-ids).

If you know the name, [search the free card finder](https://api.pull-price.com/find). Try `Cloud #10` or `Charizard ex #199/165`. If your inventory already has set codes, use the [search API](https://api.pull-price.com/docs#cards) directly.

```sh
python3 pullprice.py --find pokemon mew-23237 199/165
python3 pullprice.py --find magic fin-24219 10
python3 pullprice.py --find flesh-blood-tcg mst-23476 MST001
```

Each line shows a product ID, card name, collector number and available finishes. For example, both the standard and Marvel versions of Nuu carry MST001. Pick the matching art before saving an ID. A product can also have several finishes.

```python
from pullprice import find_printings

cards = find_printings("flesh-blood-tcg", "mst-23476", "MST001")
for card in cards:
    print(card["tcgplayerProductId"], card["name"], card["url"])
    for price in card["prices"]:
        print(price["printing"], price["market"], price["asOf"])
```

Use game and set codes from `/v1/games` and `/v1/sets`. Pass the collector number as a string without the search prefix. Keep leading zeros such as `"004/102"`. Exact lookup ignores case. It returns every matching catalog record, including unpriced cards and records without a product link. An empty list means no match. The helper requests 100 records per page and raises `PullPriceError` if a page is incomplete, a record repeats or the result exceeds 1,000 cards.

### Refresh prices for selected products

Try Charizard ex, Cloud and Nuu in one request. Quotes use the headline finish. For a different finish [use the exact-finish CSV](#price-foil-and-reverse-holo-cards-by-exact-finish) or inspect the matching entry in `prices` and check its date. A missing market price stays unknown.

```sh
python3 pullprice.py 517045 630870 551458
```

Or import the same function to price a collection.

```python
from pullprice import get_quotes

for row in get_quotes([517045, 630870, 551458]):
    if row["price"] is None:
        print(row["tcgplayerProductId"], row["status"])
        continue
    print(row["name"], row["printing"], row["price"], "USD", row["asOf"])
```

The default accepts market prices up to seven UTC days old. Set `max_age_days=0` for today only. Check the returned printing and date before valuing a copy. Use `price` (a Python `Decimal`) for calculations. The original `sourcePrice` can include excluded listings or old observations.

| When `price` is `None` | What it means |
| --- | --- |
| `not_market` | Only a listing passed the date filter. Set `market_only=False` or run `python3 pullprice.py 527024 527026 --include-asks` to allow low or mid asks. Inspect `basis` before using them. |
| `too_old`, `invalid_date`, `unspecified` | The date or basis fails the selected policy. |
| `reference_only`, `regional_only` | An archive or regional reference is available separately. |
| `no_quote` | The product has no usable TCGplayer price or Cardmarket trend. Check `retailReference` separately for dated retail prices. |
| `unknown_product` | The client put an ID from the API’s missing list back into its position. Check the product ID. |

The helper keeps the first occurrence of each ID and requests up to 100 distinct IDs at a time. A list of 201 different IDs takes three requests before retries. Free allows 10,000 requests per month and 30 per minute. [Hobby](https://api.pull-price.com/signup?plan=hobby&via=github) allows 30,000 per month and 120 per minute. [Check current plan limits](https://api.pull-price.com/v1/plans).

Keep your last complete result if `PullPriceError` is raised. A failed batch or a UTC date change stops the refresh. Short rate limits and temporary gateway errors can trigger up to two retries per batch. The helper stops on exhausted monthly quota. Run `python3 -m unittest test_quotes` with [test_quotes.py](test_quotes.py) alongside the helper to test offline.

## Build a price table by TCGplayer product ID

Show a USD headline and a separate Cardmarket EUR trend when available. Open [Fireball](https://pull-price.com/cards/magic/fourth-edition-foreign-black-bor-1688/fireball-210) or [Reconstruction](https://pull-price.com/cards/magic/sum-2642/reconstruction-77) to check the printing before you start.

This example requests five Pokémon, Magic and Flesh and Blood cards in one call. [Get a free key](https://api.pull-price.com/signup?via=github), set `PULLPRICE_KEY` on your server and save the code as `prices.mjs`. Run `node prices.mjs` with Node.js 20 or later.

```js
const key = process.env.PULLPRICE_KEY
if (!key) throw new Error('Set PULLPRICE_KEY on your server')

const ids = [517045, 630870, 551458, 109258, 211866]
const fields = 'name,tcgplayerProductId,market,regionalQuote'
const url = 'https://api.pull-price.com/v1/cards?tcgplayer_ids=' + ids.join(',') + '&fields=' + fields
const response = await fetch(url, {
  headers: { Authorization: 'Bearer ' + key },
  redirect: 'error',
  signal: AbortSignal.timeout(15000)
})
if (!response.ok) throw new Error('PullPrice HTTP ' + response.status)

const { data, missing } = await response.json()
console.table(data.map(({ name, tcgplayerProductId, market, regionalQuote }) => ({
  product: tcgplayerProductId, name,
  headlineUSD: market.price, basis: market.basis,
  printing: market.printing, usdDate: market.asOf,
  trendEUR: regionalQuote?.price ?? null, eurDate: regionalQuote?.asOf ?? null
})))
if (missing.length) console.warn('Unknown product IDs', missing)
```

- A null amount means no value in that column. A card with no quote still appears in `data`. Unknown IDs appear in `missing`.
- Check `basis` for a listing and `usdDate` for freshness. For market prices with an age limit, use [filtered quotes](#refresh-prices-for-selected-products).
- Keep the [EUR trend](https://api.pull-price.com/docs#regional) out of USD totals. A single Cardmarket product can cover multiple languages. Its product ID belongs to Cardmarket.
- Send up to 100 distinct IDs per batch. [Select fields](https://api.pull-price.com/docs#fields) to skip extra data or add `prices` for each finish. For repeat reads, [reuse the ETag](https://api.pull-price.com/docs#conditional) for the same URL and key. A `304` has no body and still counts toward quota.

## Use an existing catalog

Already have a card database? [Join cached Lorcast cards or TCGCSV price rows to price history](integrations.md#connect-a-cached-catalog) using the product IDs in your existing data.

[Match Magic retail prices by finish](integrations.md#match-magic-retail-prices-by-finish) with a three-row JSON sample. Check foil and nonfoil prices separately and reuse the same adapter for conditional refreshes.

Adding a new card to a collection? [Fill earlier dates with Python](integrations.md#backfill-a-newly-added-card) while keeping your existing observations.

## Chart a card with Node.js

Use Node 20 or newer. Set `PULLPRICE_KEY` in your server environment. Keep it out of browser bundles, logs and source control. No packages to install.

```sh
node tracker.mjs 629110 633104
```

Or use the helper in a server-side module.

```js
import { loadCards } from './tracker.mjs'

const cards = await loadCards([629110, 633104], 90)
for (const card of cards) {
  if (card.status !== 'quoted') continue
  const observations = card.points.filter(p => p.observed && p.usd != null)
  console.log(card.name, card.printing, observations.length)
}
```

Free supports two cards per history request and up to 30 days. [Hobby](https://api.pull-price.com/signup?plan=hobby&via=github) supports ten and up to 90 days. The helper removes duplicates, splits large lists by plan and returns points in date order. New products can have short histories. See [integration patterns and test cases](integrations.md).

### Refresh a chart without transferring unchanged history

Keep one tracker per API key in a server process. Call it again when your dashboard refreshes.

```js
import { createTracker } from './tracker.mjs'

const read = createTracker()
const first = await read([517045, 630870], 30)
const latest = await read([517045, 630870], 30)
```

Overlapping calls on the same tracker share one refresh when the distinct IDs, their order and the requested days match. Each caller gets an independent result. A later call rechecks the API, including after a failure.

The tracker keeps up to 16 batches in memory. Repeating the same IDs, order and window sends the previous ETag. On a [304 response](https://api.pull-price.com/docs#conditional), the server sends no JSON body and you get a copy of the saved result. Plan checks and requests still count toward your quota. The example makes at most three attempts per request for short burst limits and temporary gateway failures. It stops on monthly quota exhaustion and never substitutes old data for an error.

## Compare price history for two finishes of one card

**Which days had both a Normal and a Reverse Holofoil price for Abra?** The two finishes of Pokémon 151 Abra share TCGplayer product ID 516268 and the same PullPrice UUID. Batch history uses the headline printing. To compare finishes, request each one by name on the [single-card history endpoint](https://api.pull-price.com/docs#history).

From this repository with Python 3.10 or newer, validate the [two Abra rows](abra-finishes.csv) offline. No packages are needed.

```sh
python3 finish_history.py abra-finishes.csv --compare --check
```

[Get a free key](https://api.pull-price.com/signup?via=github) and set `PULLPRICE_KEY` in your local environment. Run the first command for a side-by-side comparison or the second for separate Pokémon, Magic and Flesh and Blood series.

```sh
python3 finish_history.py abra-finishes.csv --compare --days 30
python3 finish_history.py finishes.csv --days 30
```

On January 2, 2027 the last 30 UTC dates included 23 observed Normal rows and 20 Reverse Holofoil rows. Just **16 dates** had an average for both. The comparison returns those shared dates in chronological order. `secondMinusFirstUsd` subtracts the first finish from the second, per copy. Amounts are decimal strings. No carried prices or estimates fill the gaps. Historical averages do not establish completed sales.

For your own file, use [the same CSV columns as the exact finish price tool](#price-foil-and-reverse-holo-cards-by-exact-finish). Repeated rows for a finish combine quantities. Keep at most 20 distinct card and finish pairs per file. A mismatched product, ambiguous finish or missing printing is reported separately in series mode. A comparison needs two confirmed finishes of the same card.

The [Python client](finish_history.py) checks your plan and fetches the card identities in two calls, then makes one request per matched finish. The Abra example uses four calls before retries. A longer window than your plan allows stops after the plan check. [Estimate a year of daily updates](https://api.pull-price.com/pricing/estimate?products=2&refreshes=31&days=365&mode=printing) and allow one extra card lookup per run for this script. A longer window cannot add observations before coverage began.

## Price foil and reverse holo cards by exact finish

One TCGplayer product can cover several finishes. For example, Abra from Pokémon 151 has both Normal and Reverse Holofoil prices under product 516268. If your [inventory check](#reprice-a-csv-with-python) reports `printing_mismatch`, use the card's individual `prices` entries to check another finish.

Save [finish_prices.py](finish_prices.py), [pullprice.py](pullprice.py) and [finishes.csv](finishes.csv) together. Use Python 3.10 or newer. Validate the four-row sample offline first.

~~~sh
python3 finish_prices.py finishes.csv --check
~~~

[Get a free API key](https://api.pull-price.com/signup?via=github), set `PULLPRICE_KEY` in your local environment and run the following command with a new output filename.

~~~sh
python3 finish_prices.py finishes.csv -o priced.csv
~~~

The sample returned **$3.66 USD for seven copies** on December 29, 2026. The two Abra finishes shared one card lookup.

| Card | Finish | Copies | Market USD each | Observation (UTC) |
| --- | --- | ---: | ---: | --- |
| Abra | Normal | 1 | $0.18 | Dec 29 |
| Abra | Reverse Holofoil | 2 | $0.26 | Dec 29 |
| A Realm Reborn | Foil | 1 | $0.47 | Dec 28 |
| 10,000 Year Reunion | Rainbow Foil | 3 | $0.83 | Dec 28 |

One [cards request](https://api.pull-price.com/docs#cards) handles up to 100 distinct PullPrice card IDs before retries. Only the card IDs and field selection go to the API. The script verifies each TCGplayer product ID locally and checks the matching finish's market value and date. Each row counts separately. Keep repeated rows only for additional copies.

Read `status` before totaling. Prices stay blank for mismatched products, absent or ambiguous finishes, unverified market values and observations older than seven UTC days. The subtotal includes priced copies only. An asking price or another finish's price never fills a gap.

### Refresh the same inventory with less data

Download the latest [finish_prices.py](finish_prices.py) and [pullprice.py](pullprice.py) together. Choose a private cache directory on this computer. With `PULLPRICE_KEY` set, run these commands from the sample folder.

~~~sh
python3 finish_prices.py finishes.csv --cache-dir .finish-cache -o first.csv
python3 finish_prices.py finishes.csv --cache-dir .finish-cache -o second.csv
~~~

Each run still makes one authorized request before retries and counts toward quota. If the card data is unchanged, PullPrice can return HTTP 304 with no response body. Reordering rows or changing quantities can reuse the same card data. The script checks finishes and recalculates price age and totals for every run. An expired market price drops out even if the server returned 304. A failed request stops the export.

The optional directory stores card responses and validators. It reveals which cards you looked up. Keep it out of shared folders and version control. It contains no API key or inventory quantities. Delete it to start fresh, or omit `--cache-dir` to avoid writing a cache.

### Start with set codes and collector numbers

Save [collector_import.py](collector_import.py) and [finish_numbers.csv](finish_numbers.csv) in the same folder. Use the sample headers, preserve leading zeros like `063/165` and enter one finish per row. Run these commands separately.

~~~sh
python3 finish_prices.py finish_numbers.csv --resolve confirmed.csv
python3 finish_prices.py confirmed.csv -o refreshed.csv
~~~

Check the listed name, variant and artwork before pasting the full PullPrice card ID at each prompt. Press Enter without a choice to cancel. The sample uses three searches before paging or retries, followed by one batch price check. The resolver saves both IDs so even cards sharing a product can be distinguished. Keep `confirmed.csv` and rerun the second command with a fresh output filename for each update.

## Convert set and collector numbers to TCGplayer product IDs

Starting with a binder list instead of product IDs? [collector_import.py](collector_import.py) turns a CSV of Pokémon, Magic, Flesh and Blood or other supported cards into an [inventory for repricing](#reprice-a-csv-with-python). It asks you to confirm each product, even when only one candidate matches.

Keep [pullprice.py](pullprice.py), [watchlist.py](watchlist.py) and [the sample CSV](collector_numbers.csv) beside the script. With Python 3.10 or newer, run this offline check first.

~~~sh
python3 collector_import.py collector_numbers.csv --check
~~~

The sample has four rows and three distinct lookups. It includes two editions of Nuu with number `MST001`. For your own file, keep the header, use PullPrice game and set codes, and preserve numbers like `004/102` as text. Specify the finish for every row. Split large lists into files of at most 100 rows.

[Get a free key](https://api.pull-price.com/signup?via=github) and set `PULLPRICE_KEY` in your local environment. Run the import in a terminal. Check the card name, artwork at the listed URL and finish before entering each numeric product ID. Press Enter without a selection to cancel.

~~~sh
python3 collector_import.py collector_numbers.csv -o reviewed.csv
python3 watchlist.py reviewed.csv --inventory -o market.csv
~~~

| Sample card | Collector number | Finish | Product to verify |
| --- | --- | --- | ---: |
| Charizard ex | 199/165 | Holofoil | 517045 |
| Cloud, Midgar Mercenary | 10 | Normal | 630870 |
| Nuu, Alluring Desire | MST001 | Normal | 551458 |
| Nuu, Alluring Desire (Marvel) | MST001 | Cold Foil | 543928 |

The importer searches each distinct game, set and number once, then checks the selected card IDs and headline finishes in a single quotes request. The sample takes four requests to import and one to reprice before retries. Searches spanning more than 100 candidates require additional pages. Quantities and requested finishes stay local.

For a different finish on the same card, [resolve both IDs and price the exact finish](#start-with-set-codes-and-collector-numbers). An ambiguous product, unavailable finish or changed card identity stops the export. Check the variant in the [card finder](https://api.pull-price.com/find). A verified identity can still have a missing price. Read `status` in `market.csv` and leave missing prices blank. Keep `reviewed.csv` for future refreshes so you only need the second command with a fresh output filename.

## Reprice a CSV with Python

[Convert an Excel or Google Sheets export](spreadsheet-import.md#use-your-own-columns) if your file has extra columns or direct TCGplayer product URLs.

Download [watchlist.py](watchlist.py) and [inventory.csv](inventory.csv) into the same folder. Check the five-product sample with Python 3.10 or newer. This command runs offline without a key.

```sh
python3 watchlist.py inventory.csv --check
```

[Get a free key](https://api.pull-price.com/signup?via=github) and set `PULLPRICE_KEY` in your environment. Use a new output filename each time.

```sh
python3 watchlist.py inventory.csv --inventory -o market.csv
```

The [December 28 sample](https://api.pull-price.com/examples/inventory-2026-12-28.csv) priced 14 of 15 copies at $1,060.55 USD in one request. The Fireball row has a €0.97 Cardmarket trend in its own column. The two Nuu products share MST001 but have different finishes and prices. [See the calculation](https://api.pull-price.com/watchlist?via=github).

- Keep only `tcgplayer_id`, `quantity` and `printing` in a UTF-8 CSV. Use a product ID, never a SKU. The script also accepts `TCGplayer ID`, `tcgplayerProductId`, `qty` and `finish`. Header case is ignored.
- Omit the quantity column for one copy each. Otherwise use whole numbers from 1 to 1,000,000. Blank quantities, extra headers and incomplete batches stop the import.
- An empty finish accepts the product’s headline printing. A supplied finish must match after ignoring case and extra spaces. Check `printing_mismatch` against `requested_printing` and `printing`. The script combines quantities only for the same ID and requested finish.
- Only USD market quotes up to seven UTC days old contribute to `line_usd` and the subtotal. Old or unknown prices, asks, archive, regional and retail observations stay out. Blank prices are unavailable. An unavailable subtotal means zero copies qualified.
- Expect one [quotes request](https://api.pull-price.com/docs#quotes) per 100 unique products, plus a plan check above 100. A 1,000-product run takes 11 calls before retries. Only IDs are sent. Quantities and requested finishes stay local.

### How many API calls does a CSV price history refresh use?

Use [watchlist.csv](watchlist.csv) or your own file. The offline check counts distinct product IDs, including repeated products just once. No key or upload is required.

```sh
python3 watchlist.py watchlist.csv --check --days 90
```

The four sample products need three requests per run on Free, capped at 30 days. Hobby can request 90 days in two calls including the plan check. At 30 runs that is 90 calls on Free or 60 on Hobby before retries. [Compare the sample plans](https://api.pull-price.com/pricing/estimate?products=4&days=90&refreshes=30#result). Opening the generated link shares only your product count, requested days and refresh count. Actual price history varies by printing.

With a [free key](https://api.pull-price.com/signup?via=github) set in your environment, export a 30-day history report.

```sh
python3 watchlist.py watchlist.csv --days 30 -o prices.csv
```

The script uses the first and last recorded nonblank daily averages for `first_day` and `last_day`. Carried values are excluded. Fewer than two recorded averages leave `change_usd_per_card` blank. An unchanged pair of recorded prices gives zero.

[Download the four-card result from December 29, 2026](snapshots/history-2026-12-29.csv). Mickey Mouse had a December 28 market quote, but its last recorded daily average was December 23. Ten recorded averages supported a $1.66 decrease from November 30 to December 23. A newer quote can coexist with an older last recorded change.

The history report keeps the 15 columns in the [older example](https://api.pull-price.com/examples/prices-2026-12-26.csv), which used window endpoints including carried prices. Inspect `basis`, `as_of` and `status` before using history values. They can include older prices, listing asks or unspecified quotes. Use `--inventory` for a market subtotal. See [batch history](https://api.pull-price.com/docs#batch-history) for plan limits.

Run `python3 -m unittest test_watchlist` for offline checks.

## Compare two inventory exports offline

Did the market move, or did a card lose its quote? Put [compare_inventory.py](compare_inventory.py) beside [watchlist.py](watchlist.py) and use Python 3.10 or later. From this repository’s root, compare the two included [sample exports](snapshots) without a key or network access.

~~~sh
python3 compare_inventory.py 2026-12-28 snapshots/inventory-2026-12-28.csv 2026-12-29 snapshots/inventory-2026-12-29.csv
~~~

The 14 comparable copies fell by **$2.88**. Three Charizard ex cards fell by $1 each, two Clouds gained $0.06 each and both Nuu versions held steady. Fireball had only a euro reference. The quoted subtotal went from $1,060.55 to $1,057.67.

For your own [inventory exports](#reprice-a-csv-with-python), pass each file’s UTC export date followed by its filename, earlier export first. Keep the original headers and values. Each quoted observation must be within seven days of its export date. The report compares saved snapshots and makes no claim about prices today.

- Read the JSON field `summary.price_change_cents` for movement in integer USD cents. A null value means there were no comparable copies. Zero means the comparable copies had no net change.
- Rows match by product ID and requested finish. The tool checks the returned card name, game, set, collector number and printing, and excludes observations that moved backward in time. It uses the smaller quantity for the price comparison.
- `other_subtotal_changes_cents` explains changes to the quoted subtotal from added or removed copies, lost or newly available quotes and changes in identity or date. A negative `quote_lost` removes an old amount from the subtotal. The missing price stays null.
- Inspect `rows` for each pair of statuses and dates. A changed requested finish appears as a removed line and an added line. This report cannot infer buys, sales or realized gains.

Run `python3 -m unittest test_compare_inventory` for the offline comparison tests.

## Watch targets in Google Sheets

In a blank private spreadsheet, name the tab `Watchlist`. Paste this into A1 with columns A through J empty.

```text
=IMPORTDATA("https://api.pull-price.com/sheets/demo.csv")
```

[Open the setup guide](https://api.pull-price.com/sheets?via=github) to replace the sample with your private formula. Anyone with that link can read your saved products and targets. Rotate or revoke it on your dashboard. Keep your API key out of the spreadsheet.

**Preview four public targets without a key.** Copy [PriceAlerts.gs](PriceAlerts.gs) into Extensions → Apps Script in a sheet only you can edit. Save and refresh the sheet. Choose **PullPrice → Preview sample alerts** and review Google’s permissions. The preview reads only the public demo feed. It shows the printing, USD quote, date, target and status. Only hits would be included in a first digest. No email is sent and no schedule or settings change.

For optional daily email, put your private formula in Watchlist A1. Choose PullPrice → Enable daily price alerts and review Google's requested permissions. Choose Check now for the first report or Stop alerts to remove the trigger. Checks run during the 9 a.m. hour in the script's time zone. They fetch the private feed directly, so a cached sheet can show different data. Google sends new matches to the account that enabled alerts, subject to its quotas. After replacing the link, paste the new formula and enable alerts again.

## Data limits

Check the printing and date before using a price. A low or mid ask is a listing. An unspecified quote lacks a verified price type. A daily observation need not represent a sale. Carry-forward points are marked `observed: false`. Missing prices stay missing. Check [plans](https://api.pull-price.com/pricing?via=github) and [terms](https://api.pull-price.com/terms) for your use case.

## Check a change or report card data

[Run the five-minute offline checks](CONTRIBUTING.md) or [report a public card discrepancy](https://github.com/A5omics/pullprice-examples/issues/new?template=card-data.yml). Keep credentials and private inventory out of reports. [Review SDK compatibility by release](https://github.com/A5omics/pullprice-examples/releases).

[Compare the monthly cost of running a feed and using an API](cost.md) for a 1,000-product history dashboard. [Estimate calls for specific finishes and graded history](cost.md#estimate-history-costs-by-finish-or-grade).

[Embed two card prices without a key](widget/README.md) using a responsive HTML example for the Normal and Marvel printings of Nuu.

[Try a WooCommerce price reference block](woocommerce/README.md) for simple products. The market quote stays separate from your selling price.
