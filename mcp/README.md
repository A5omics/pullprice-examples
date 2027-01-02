# PullPrice trading card price history MCP server and Node.js client

[Install the PullPrice MCP desktop bundle](bundle/) for card search, market quotes and price history. Try the usage estimate without a key.

## Install PullPrice Public in Claude Code

Start in the project where you want to use the tools. You need Git, Node.js 22.12+, Python 3.10+ with SSL and a Claude Code version that accepts JSON on stdin. Check `claude mcp add-json --help` for the stdin option. Use a terminal on macOS or Linux.

```sh
git clone --depth 1 https://github.com/A5omics/pullprice-examples.git
npm ci --ignore-scripts --prefix pullprice-examples/mcp
node pullprice-examples/mcp/public-config.mjs --verify
```

Check the four product IDs and quote dates in the report. The check reads public checklists and leaves your settings alone. To register the server for your own use in this project, run these commands from the same directory.

```sh
node pullprice-examples/mcp/public-config.mjs --claude | claude mcp add-json --scope local pullprice-public -
claude mcp get pullprice-public
```

Look for a connected server. Open Claude Code in this project and ask “Use lookupPublicCards with edition auto for 517045, 630870 and 551458. Give the finish, market USD, quote date and source for each. Leave missing prices blank.”

The [local scope](https://code.claude.com/docs/en/mcp) keeps the registration out of shared project settings. The server uses absolute paths to this checkout, Node and the Python directory. If you move them, remove the entry with `claude mcp remove --scope local pullprice-public` and register again. If the name is already in use, inspect the existing entry first.

For daily history, [preview two Pokémon printings](https://api.pull-price.com/try?via=github&product=517045&compare=516654#selected-api). The public server needs no API key. Keep account keys out of chat and shared settings.

## Set up a Pokémon, Magic and Flesh and Blood price MCP server

Use Node.js 22.12+ and Python 3.10+ to connect a local agent to public card prices. No API key is needed. From a terminal with Git, run the following commands.

```sh
git clone --depth 1 https://github.com/A5omics/pullprice-examples.git
cd pullprice-examples/mcp
npm ci --ignore-scripts
node public-config.mjs --verify
```

The command starts a temporary stdio server, checks eight tools and looks up Charizard ex, Cloud, Nuu and Dodrio using three public set checklists. It writes a Markdown table to stderr with card links, set sources, finishes, market prices, individual quote dates and history previews. Only the configuration JSON goes to stdout. Run `node public-config.mjs` without the flag to check the connection offline after installing the dependencies.

[See the tested Node.js and Python clients](clients.md) for versions, expected product IDs and an independent Python check.

Merge the `pullprice-public` entry into your [client’s local MCP settings](#connect-an-agent-over-stdio). Keep your other servers. The command writes no settings and includes no API key. Keep the generated paths local and regenerate them after moving the checkout or changing runtimes.

Try asking “Use lookupPublicCards with edition auto and IDs 517045, 630870, 551458 and 516654. Show the printing, market USD, quote date and source for each. Leave missing prices blank.” [See the exact tool arguments](#compare-pokémon-magic-and-flesh-and-blood-prices-without-a-key).

Public batch lookup covers seven set checklists. For a product outside those sets or for daily observations, [preview a two-card history request](https://api.pull-price.com/try?via=github&product=517045&compare=516654#selected-api) and [connect the history server](#compare-two-pokémon-printings).

Working with a local catalog? [Check TCGCSV product IDs and finishes or Lorcast IDs offline](../integrations.md#check-product-ids-and-printings-offline) before sending requests. This standalone Node.js command works without starting MCP.

## Search market coverage by set

Public MCP 1.21.0 adds `searchSetCoverage`. After installing the dependencies in the `mcp` directory, try these commands there. They read the local [January 2 snapshot](../set-coverage.md) without a key or network request.

```sh
node public-client.mjs sets magic "FINAL FANTASY"
node public-client.mjs sets pokemon 151
node public-client.mjs sets flesh-blood-tcg mistveil
```

Try asking your agent “Which Flesh and Blood sets have at least 100 mapped products and 90% market coverage? Cite the snapshot and show every page.”

```json
{"game":"flesh-blood-tcg","minMarket":90,"minProducts":100,"page":1}
```

Keep the filters and use `nextPage` until it is null. The January 2, 2027 snapshot has 21 matching sets across three pages. For a single result use `{"game":"magic","code":"fin-24219"}`. Check `measuredUtc` before quoting the 642 eligible products out of 644. A name search can also return Commander, Art Series and Through the Ages.

Each row counts mapped products once. Only `market` counts toward the USD market percentage. For example, `psal-2989` has 240 EUR-only references and one qualifying USD market product. A zero count leaves individual prices unknown. Coverage spans 3,636 sets, while the separate public card quote tools cover seven checklists.

[Search in a browser](https://api.pull-price.com/coverage/sets) · [Get a free key for current quotes](https://api.pull-price.com/signup?via=github)

## Make a cited Pokémon, Magic and Flesh and Blood price report

After installing the dependencies above, run either command from the mcp directory. No API key or agent settings are needed.

```sh
node public-client.mjs report 517045 630870 551458 516654
node public-client.mjs report 543928 551458
```

The first command returns a Markdown table across three games. The second compares two versions of Nuu, Alluring Desire with collector number MST001. Check the card links for the artwork and verify the finish before using the [two-card history preview](https://api.pull-price.com/try?via=github&product=543928&compare=551458). To save a report, redirect stdout to a new Markdown file.

Pass one to ten distinct TCGplayer product IDs, direct product links, HTTPS PullPrice card links or complete PullPrice card page titles. The local client calls `lookupPublicCards` once with edition `auto`. Each row links to the set CSV and shows its own USD market date. The check date records when the checklist was read. Quotes can have different dates. Blank amounts include missing finishes, asking prices and observations older than seven days. A missing match only describes the seven public sets. The report keeps the original order and never totals an incomplete collection.

### Compare prices from card links

Copy the card page address from a search result or browser. From the mcp directory, try this three-game report.

```sh
node public-client.mjs report \
  https://pull-price.com/cards/pokemon/mew-23237/charizard-ex-199-165-199-165 \
  https://pull-price.com/cards/magic/fin-24219/cloud-midgar-mercenary-10 \
  https://pull-price.com/cards/flesh-blood-tcg/mst-23476/nuu-alluring-desire-marvel-mst001
```

For an agent, call `lookupPublicCards` with `edition` set to `auto` and the three URLs in `values`. Expect IDs 517045, 630870 and 543928 in order. You can mix links, titles and IDs. Use each product once.

The client matches links locally against seven public sets, ignores query strings and fragments, and checks the matched products against public set files. It never follows the pasted address. Use clean links without private parameters. If any card link falls outside the directory, the batch stops before downloading prices. Check up to ten such links with `node public-client.mjs links CARD_URL` and confirm the printing before requesting history.

### Check prices from copied page titles

From the `mcp` directory, put each complete browser title in quotes. This command looks up Cloud and Nuu by title and Charizard ex by ID.

```sh
node public-client.mjs report "Cloud, Midgar Mercenary 10 · FINAL FANTASY price history | PullPrice" "Nuu, Alluring Desire (Marvel) MST001 · Cold Foil · Part the Mistveil price history | PullPrice" 517045
```

The first column should read **630870**, **543928**, **517045** in that order. Check the finish and date on each row. The report includes the same IDs in the optional history commands. Reading the public report uses no API key.

For an agent, pass the same strings to `lookupPublicCards` with `edition` set to `auto`. The tool resolves titles offline before requesting the relevant public checklists. Partial names, unknown titles and duplicates stop the batch before any download. If a title fails, [find the exact product](https://api.pull-price.com/find?via=github) and check its set and finish. A conflicting live identity stops the report. A product missing from its checklist keeps its place with a blank price.

### Export the same cards to 30 days of price history

For three to ten IDs, the report now includes a request estimate and a choice of Node.js or Python for the entire list. In an MCP client, ask “Show the estimate and history command for these IDs in order. Do not run it.” Look for `fullCatalog.estimate`, `fullCatalog.signup` and `fullCatalog.history` in the result of `lookupPublicCards`. Opening signup leaves the selection in your local command.

For the four-card example, [check the call count](https://api.pull-price.com/v1/estimate?products=4&refreshes=1&days=30) and [get a free key](https://api.pull-price.com/signup?via=github). Set `PULLPRICE_KEY` locally through your secret manager. Keep credentials out of prompts. Choose **one** of the following commands to avoid using quota twice.

From the `mcp` directory, use the same Node.js installation you used for setup. The history command requires no Python. An agent can show it as `fullCatalog.nodeHistory`. It runs separately from the public MCP server.

```sh
node history-report.mjs 517045 630870 551458 516654
```

The JSON array follows the input order. Each product includes `quoteStatus` for its current quote and `observations` for dated USD averages. An unknown product has status `unknown_product`. An empty array means there are no observed values in this window. Carried prices and null amounts are omitted.

Alternatively, from the repository root with Python 3.10+

```sh
python3 pullprice.py --history 30 --observed-only 517045 630870 551458 516654
```

Free uses one plan check and two history requests before retries. Read one JSON object per product in input order. Verify the printing and dates. Observations may include asking prices. Leave missing dates blank.

For the original public prices as JSON, from the mcp directory run `node public-client.mjs auto batch 543928 551458`. For a history export from a TCGCSV file, [try the offline Node.js example](../tcgcsv-history.md).

## Compare two Pokémon printings

Which **Dodrio 085/165** has more observed price history? [Preview both cards](https://api.pull-price.com/try?via=github&product=565454&compare=516654) without a key. The [dated Python CSV](../snapshots/dodrio-2026-12-30.csv) has 20 daily averages for Prize Pack Cosmos Holo and 26 for Scarlet & Violet 151 over the 30 days ending December 30, 2026.

For a fresh comparison, use Node.js 22.12+ from the repository root. Set a [free key](https://api.pull-price.com/signup?via=github) locally in `PULLPRICE_KEY`. Keep credentials out of agent prompts. On a fresh checkout, install dependencies and run setup once. Setup verifies the server download against the pinned SHA-256 digest. For later refreshes, run only the watch command from the mcp directory.

```sh
cd mcp
npm ci --ignore-scripts
node setup.mjs
node client.mjs watch 565454:77946dc2-4d7c-4b7d-8b11-e3a1ce36c316:f-SG9sb2ZvaWw 516654:9f0a1519-ce0d-4b76-bfa0-49b5cfa1feb6:f-SG9sb2ZvaWw --days 30 --view observations
```

This starts the local stdio server and calls `getBatchHistory` once. The client checks both UUIDs and the Holofoil finish. For an agent with the server connected, use these tool arguments and verify each returned ID and printing against [the inventory](../dodrio.json) before reporting any amounts.

```json
{"tcgplayer_ids":[565454,516654],"days":30,"view":"observations"}
```

Count entries in each matching card’s `observations`. Report the dates, printing, product link and USD averages. These can include listings. Never substitute carried days or zeroes for missing observations. To reproduce a chart with gaps, [use the Python CSV exporter](../uuid-history.md#pokémon-tcg-batch-price-history-in-python).

## Find Flesh and Blood Marvel pairs

Use the public MCP server to identify the two products behind a printed number. The December 30, 2026 directory covers 133 pairs in 17 sets. The lookup runs offline after setup.

```sh
node public-client.mjs fab MST001
node public-client.mjs fab 543928
```

Ask an agent to call `matchFabMarvelPair` with `{"value":"MST001"}`. Both Nuu cards say MST001. The result keeps Normal (551458) and Marvel Cold Foil (543928) separate. A collector number leaves `selectedProductId` null. A TCGplayer ID selects that exact product while keeping both rows in Normal, Cold Foil order. An `outside_sample` result means the directory has no match.

For quotes, call the tool named in `lookup.name` with `lookup.arguments`. Check both product IDs, card IDs and printings against the directory. Use only `quoted` market amounts, divide cents by 100 and cite each page, source and quote date. Public checklists cover only a subset of sets. Leave unavailable amounts blank. Open [the Nuu history preview](https://api.pull-price.com/try?via=github&product=551458&compare=543928) or use the returned `preview` for another pair. Choose **Value your copies** under the charts to set quantities when both cards have a price on a shared date.

[Resolve 133 Normal and Marvel Cold Foil pairs offline](../flesh-and-blood-history.md) with Python 3.10+. From this directory run `python3 ../fab_marvel.py MST001`. Check both product links before using the returned IDs. From the repository root, run the returned Node.js command locally with PULLPRICE_KEY to get observed history. Keep credentials out of agent prompts.

## Match Japanese Pokémon Cardmarket IDs to TCGplayer IDs

The public MCP tool `matchJapanesePokemonIds` uses an offline directory of 421 Japanese cards across 116 sets. It makes no network requests. [Try the browser lookup](https://api.pull-price.com/japanese-pokemon-ids) or run these equivalent commands from the mcp directory after setup.

```sh
node public-client.mjs japanese cardmarket 557270 551691
node public-client.mjs japanese tcgplayer 573596 574858
```

An agent can call the tool with the following arguments.

```json
{"market":"cardmarket","ids":[557270,551691]}
```

Check Viridian Forest 068/054 and Altaria GX 239/150 against the linked cards. Supply one to ten distinct numbers from the same marketplace. Results preserve input order. An `outside_sample` result leaves `next` null for the whole batch. An ID match alone gives no price or finish guarantee.

For one or two matches, `next.resolvePublicCardLinks` contains arguments for a live identity check. Use it only if the user wants those card links checked. After confirming the products and printings, [preview the pair without a key](https://api.pull-price.com/try?via=github&product=573596&compare=574858) or run the optional command from `next.observedHistory` with a local `PULLPRICE_KEY`. This separate client uses API requests.

```sh
node history-report.mjs 573596 574858
```

Check each returned card ID and printing. Count the entries in `observations` for recorded dates. Prices carried forward are excluded, averages can include listings and a single observation cannot establish a trend. [Directory sources, limitations and Python guide](../pokemon-japan.md#match-japanese-pokémon-tcgplayer-ids-to-cardmarket-ids).

## Compare Magic retail prices by language and finish

[Spanish Gala Greeters #460](https://pull-price.com/cards/magic/ump-1163/gala-greeters-spanish-460) and [Korean Gala Greeters #457](https://pull-price.com/cards/magic/ump-1163/gala-greeters-korean-457) are different foil printings. On December 29, 2026, the Spanish page listed Card Kingdom at $17.99 and Mana Pool at $25.00. The Korean page listed Card Kingdom at $79.99. A missing store has no verified value for that printing.

In the `mcp` directory with Node.js 22.12+ and Python 3.10+ on your path, run the public client. Skip installation if dependencies are already installed. This lookup needs no API key.

```sh
npm ci --ignore-scripts
node public-client.mjs retail https://pull-price.com/cards/magic/ump-1163/gala-greeters-spanish-460 https://pull-price.com/cards/magic/ump-1163/gala-greeters-korean-457
```

An agent can call `lookupMagicRetail` with one or two exact Magic card links in `urls`. Confirm the product ID, set, language, finish and collector number when present. Leave unnumbered cards unnumbered. Cite the page URL, store, MTGJSON and `asOf`. Convert `retailUsdCents` to dollars. A null reference is unknown. These are dated store prices only. Never report them as offers, stock, market prices, sales or portfolio values. [Python version and response fields](../card-link.md#compare-magic-retail-prices-by-language-and-finish).

## Start with a public lookup

Connect a local Model Context Protocol client to PullPrice over stdio. Estimate your batch history costs without creating an account. Then [search for your own card](#search-your-own-catalog) and confirm a printing before asking for its USD market price.

## Identify a card from a PullPrice search result

To check a price before installing MCP, [run the Python link example](../README.md#get-a-market-price-from-a-pullprice-card-link). It verifies one or two card pages against public checklists and prints dated market quotes when available.

[Gardevoir ex in Prize Pack Series](https://pull-price.com/cards/pokemon/prize-pack-series-cards-22880/gardevoir-ex-086-198-086-198) and [Gardevoir ex in Scarlet & Violet](https://pull-price.com/cards/pokemon/svi-22873/gardevoir-ex-086-198-086-198) share **086/198**. A link identifies which set to check. From the repository root with Node.js 22.12+, run this offline.

```sh
node mcp/discover.mjs card https://pull-price.com/cards/pokemon/svi-22873/gardevoir-ex-086-198-086-198
```

In MCP use `discoverPublicCard` with `{"by":"card","value":"https://pull-price.com/cards/pokemon/svi-22873/gardevoir-ex-086-198-086-198"}`. Expect product **487951**. The seven-set snapshot ignores query strings and fragments. A miss only means this local sample lacks the link.

For a live check, use `resolvePublicCardLinks` to verify the page. Confirm the printing, pass its `lookup` to `lookupPublicCard` when available and compare the returned ID and card URL. Cite the card page for the printing and the live checklist for the USD market observation with its date. If the identities disagree or the quote is unavailable, leave the price out.

The same workflow works for [Cloud, Midgar Mercenary in Final Fantasy](https://pull-price.com/cards/magic/fin-24219/cloud-midgar-mercenary-10) and [Nuu, Alluring Desire in Part the Mistveil](https://pull-price.com/cards/flesh-blood-tcg/mst-23476/nuu-alluring-desire-mst001).

## Find the set before checking a price

From the repository root, try these offline searches with Node.js 22.12+ alone. No API key or package installation is needed for this step.

```sh
node mcp/discover.mjs number 086/198
node mcp/discover.mjs name Charizard
node mcp/discover.mjs name Charizard 2
node mcp/discover.mjs name "Cloud #10"
node mcp/discover.mjs name "Nuu #MST001"
node mcp/discover.mjs name "Gardevoir ex #086/198"
node mcp/discover.mjs product 518689
node mcp/discover.mjs product "https://www.tcgplayer.com/product/517045"
```

If you have both clues, use part of the name followed by `#` and the exact printed number. An agent can pass `{"by":"name","value":"Cloud #10"}` to `discoverPublicCard`. The number alone matches four products. Adding Cloud narrows it to [Cloud, Midgar Mercenary](https://api.pull-price.com/prices/mtg-final-fantasy#product-630870).

### Search without a number sign

```sh
node mcp/discover.mjs name "Cloud 10"
node mcp/discover.mjs name "Nuu MST001"
node mcp/discover.mjs name "Gardevoir ex 86/198"
```

The offline search checks both the title and a possible collector number at the end. The three examples above suggest one Final Fantasy printing, two Part the Mistveil printings and two Pokémon printings respectively. Suggestions carry no quote and do not count toward `matches`.

### Find a card by browser title

If you copied the whole title of a PullPrice card page, give it to `discoverPublicCard` with `by` set to `name`. You can also run this from the repository root.

```sh
node mcp/discover.mjs name 'Cloud, Midgar Mercenary 10 · FINAL FANTASY price history | PullPrice'
```

This finds [Cloud, Midgar Mercenary](https://api.pull-price.com/try?via=github&product=630870) in FINAL FANTASY. Both `price` and `price history` titles work. Keep the set, punctuation, printed number and any finish or TCGplayer ID intact. Search runs offline across seven sets. Confirm the candidate, pass its `lookup` to `lookupPublicCard`, then check the returned printing and date before quoting. If a title changed, use the original card URL with `resolvePublicCardLinks`.

For **Dodrio 085/165**, the number appears in the Cosmos Holo title. The Pokémon 151 title simply says Dodrio. Check both `candidates` and `numberSuggestions` before choosing an edition.

For example, **Nuu MST001** could mean [Marvel](https://api.pull-price.com/prices/fab-part-the-mistveil#product-543928) or [regular](https://api.pull-price.com/prices/fab-part-the-mistveil#product-551458). Ask which printing the user has. After confirmation, pass that suggestion’s `lookup` to `lookupPublicCard` and verify the returned product ID, date and finish. To inspect both histories, [compare the two Nuu printings](https://api.pull-price.com/try?via=github&product=543928&compare=551458).

If you only have the digits before the slash, try `node mcp/discover.mjs name "Dodrio #85"` or pass `{"by":"name","value":"Dodrio #85"}` to `discoverPublicCard`. The local directory returns zero exact matches and two unpriced suggestions for 085/165. Ask which set and artwork the user has. For Pokémon 151, confirm product **516654** before passing its `lookup` to `lookupPublicCard`. The Prize Pack printing has a different ID. Never quote a suggested product from its number alone.

If you entered `Gardevoir ex #86/198`, the exact match count stays at zero. Check `numberSuggestions` for **086/198**. Compare the set logo before choosing a printing. Use its `preview` to check price history or pass its `lookup` to `lookupPublicCard` for a current quote. Suggestions contain no prices. With a set selected, the agent only suggests cards in that set.

To see both price histories, open the `comparisonPreview` URL in the search result. Try [both Gardevoir ex printings](https://api.pull-price.com/try?via=github&product=518689&compare=487951) or [both Nuu printings](https://api.pull-price.com/try?via=github&product=543928&compare=551458). Check the IDs and submit the form. Each candidate also has a single-card `preview`. The offline search sends no requests and a link alone cannot confirm price availability.

For current prices, an agent can pass `comparisonLookup` directly to `lookupPublicCards`. For Gardevoir ex the arguments are `{"edition":"auto","values":["518689","487951"]}`. Both comparison fields appear only when the entire search has exactly two distinct matches. Check both live IDs, dates and finishes before quoting. Keep missing prices separate.

Some cards still need a choice. **Nuu #MST001** has both a standard and a Marvel printing. Gardevoir ex **086/198** appears twice. Compare the set logo with your card before checking a price.

| Set | TCGplayer ID | Live checklist |
|---|---:|---|
| Pokémon Prize Pack Series | 518689 | [Check Prize Pack](https://api.pull-price.com/prices/pokemon-prize-pack-series#product-518689) |
| Pokémon Scarlet & Violet | 487951 | [Check Scarlet & Violet](https://api.pull-price.com/prices/pokemon-scarlet-violet#product-487951) |

The Dec 30, 2026 directory lists 3,387 products across seven sets. It contains no prices. Keep leading zeros. For a miss, try [the full catalog](https://api.pull-price.com/find).

### Find a printing by set and collector number

Use `discoverPublicCard` offline with `{"by":"number","value":"086/198","edition":"pokemon-scarlet-violet"}`. This selects Gardevoir ex 487951. The Prize Pack card 518689 shares that number. To reproduce from the mcp directory, run

```sh
node discover.mjs number 086/198 1 pokemon-scarlet-violet
```

For name or number searches, `setCounts` covers all matching editions before filtering. The optional `edition` restricts candidates and suggestions. Start at page 1 when changing sets. Confirm the set with the collector before switching. With two treatments in the same set, such as Nuu MST001 in `fab-part-the-mistveil`, compare both or ask which one they own. Discovery never fetches prices.

With [the public server connected](#connect-an-agent-over-stdio), ask your agent to call `discoverPublicCard` with `{"by":"number","value":"086/198"}`. Follow `nextPage` using the same query and the returned page number as `page`. Ask the collector to confirm the printing. Pass the chosen candidate’s `lookup` unchanged to `lookupPublicCard`. Verify the ID, name, number and finish against the live result. If the identity changed or the price is unavailable, leave it blank.

## Look up a TCGplayer product link with MCP

Ask the agent to call `discoverPublicCard` with `{"by":"product","value":"https://www.tcgplayer.com/product/517045"}`. The local directory identifies Charizard ex, 199/165 from Pokémon 151. Confirm that printing, then pass its `lookup` object to `lookupPublicCard`. Check the returned product ID, finish, price basis and date. A missing quote means the price is unavailable.

Both tools accept a decimal ID, `id:517045` or a direct TCGplayer product link up to 512 characters. The tools extract the ID locally and never open the pasted URL. Use clean links because your chat client or shell may retain inputs. For names and collector numbers outside the sample, use the [full catalog finder](https://api.pull-price.com/find).

### When the set does not contain the product

Try `node discover.mjs product 8989`. Black Lotus from Unlimited Edition is outside the seven sample sets. The result keeps zero matches and offers [a full catalog preview for product 8989](https://api.pull-price.com/try?via=github&product=8989). Choose **Show prices** and confirm the card and printing. If the product is unknown or has no recorded history, leave the price unavailable.

For an exact ID missing from a sample, read `catalogChecks` in the result. Each entry includes the numeric `tcgplayerProductId` and a `preview` link. When another sample set contains the same ID, inspect `candidate` and confirm the printing before passing its `lookup` to `lookupPublicCard`. These suggestions do not add prices to the response. A batch keeps the original `missingProductIds`. The server never opens a preview or changes sets automatically.

## Look up real card prices without a key

Know the set? Call `lookupPublicCard` directly with `{"edition":"mtg-final-fantasy","by":"name","value":"Cloud #10"}`. The server checks both clues against one live set download. A query for `Nuu #MST001` in `fab-part-the-mistveil` returns two products. Ask which printing the user has before quoting a price.

Use Node.js 22.12+, npm and Python 3.10+ on macOS or Linux. Clone the repository so the server can use [the public CSV reader](../public_prices.py). From the repository root run

```sh
cd mcp
npm ci --ignore-scripts
node public-client.mjs pokemon-151 number 199/165
node public-client.mjs mtg-final-fantasy name "Cloud Midgar Mercenary"
node public-client.mjs mtg-final-fantasy name "Cloud #10"
node public-client.mjs fab-part-the-mistveil name "Nuu #MST001"
node public-client.mjs pokemon-151 product "https://www.tcgplayer.com/product/517045"
node public-client.mjs mtg-final-fantasy name Cloud
node public-client.mjs fab-part-the-mistveil number MST001
```

Names can omit punctuation and accents. A search for `Cloud Midgar Mercenary` includes several treatments. Add `#10` to narrow the result, then verify the printing before using the price.

The two Pokémon 151 commands identify the same Charizard ex. The MST001 search can return both Nuu and Nuu (Marvel). Compare the card links and product IDs before choosing. For Pokémon Prize Pack Series, run `node public-client.mjs pokemon-prize-pack-series product 475982` for Charizard V 019/189. Check the number before quoting a price. Charizard V 017/172 is a different printing. The other set codes are `pokemon-scarlet-violet`, `mtg-foundations` and `fab-welcome-to-rathe`. A name needs at least three characters. Keep leading zeros on collector numbers.

### Compare Pokémon, Magic and Flesh and Blood prices without a key

Use **PullPrice Public MCP 1.16.0** to check one to ten distinct TCGplayer product IDs or product links in input order. No API key is required. From a fresh checkout with Node.js 22.12+ and Python 3.10+, run these commands from the repository root.

```sh
cd mcp
npm ci --ignore-scripts
node public-client.mjs auto batch 517045 630870 551458 516654
```

Expect Charizard ex (Pokémon 151), Cloud (Magic Final Fantasy), Nuu (Flesh and Blood Part the Mistveil) and Dodrio (Pokémon 151). The two Pokémon cards share one checklist download. This example reads three checklists with at most two downloads in progress.

For an agent connected to `pullprice-public`, call `lookupPublicCards` once with these arguments.

```json
{"edition":"auto","values":["517045","630870","551458","516654"]}
```

Check each row’s `edition`, printing, `source`, `checkedUTC` and `asOf`. Observation dates can differ. Divide `marketUsdCents` by 100 for `quoted` rows only. Keep missing prices blank. A failed download or conflicting UTC check dates stop the whole comparison.

`missingProductIds` lists every ID without a returned row. The subset in `unresolvedProductIds` could not be routed to a unique set in the seven-set directory. Use `catalogChecks` to check those manually. A missing ID says nothing about full catalog availability.

When `edition=auto` misses an ID, offer `fullCatalog.signup` to check the entire list. A one or two card link keeps the selection. Larger lists open signup without a selection. Both `fullCatalog.prices` and `fullCatalog.history` keep all requested IDs in order. Run them from the repository root with Python 3.10+ and `PULLPRICE_KEY` set locally. Never paste a key into chat. Check each set and finish before using prices. Never total partial results.

Try `node public-client.mjs auto batch 517045 724662 630870` from the mcp directory. The public tool checks two products in the sample and leaves 724662 unresolved. The full catalog commands include all three. For repeat lookups, [save the exact printings to a local inventory](../product-inventory.md) with `python3 product_inventory.py --save cards.json 517045 724662 630870` from the repository root.

For a history preview, request exactly two products. Try this from `mcp/`.

```sh
node public-client.mjs auto batch 517045 630870
```

Both matches must be present to return `comparisonPreview`. [Preview both histories](https://api.pull-price.com/try?via=github&product=517045&compare=630870). To [export history for all four IDs](../README.md#get-card-price-history-with-python), set a [free key](https://api.pull-price.com/signup?via=github) locally in `PULLPRICE_KEY` and run `python3 ../pullprice.py --history 30 --observed-only 517045 630870 551458 516654` from `mcp/`.

### Compare multiple printings in one download

With the same setup, run these commands from `mcp/`. Each command downloads one live checklist, even for ten products.

```sh
node public-client.mjs pokemon-151 batch 517045 502558 517017
node public-client.mjs mtg-final-fantasy batch 630870 630878 630880 630884
node public-client.mjs fab-part-the-mistveil batch 543928 551458
```

For an agent, call `lookupPublicCards` with `{"edition":"fab-part-the-mistveil","values":["543928","551458"]}`. Both Nuu printings share MST001. Compare the returned names, product IDs, finishes and dates separately. Use 1 to 10 distinct IDs or direct TCGplayer links in the same set. Each batch downloads a fresh checklist and validates it once for all requested IDs. [Use the same reader from Python](../#look-up-a-card-price-without-an-api-key). After confirming a variant, open its `preview` link for price history or pass its exact product ID to `lookupPublicCard` in the same session. The single lookup can reuse the matching row for up to 60 seconds without another download. Missing IDs still trigger a fresh lookup. Each successful batch replaces earlier cached results for that set.

When both IDs in a two-product request match, open `comparisonPreview` and choose **Show prices** for both histories. [Try both Nuu printings](https://api.pull-price.com/try?via=github&product=543928&compare=551458). For a larger list, confirm two products and request that pair separately. A preview link does not guarantee history is available.

Matched rows retain request order. Join by `tcgplayerProductId` because IDs absent from this set appear only in `missingProductIds`. A matched row with `marketUsdCents: null` has no qualifying price. Never count it as zero. If the checklist fails validation, discard the entire batch. For larger mixed lists or other sets, [price a collection](../inventory.md) with the authenticated API.

### Connect an agent over stdio

For clients that accept `mcpServers` JSON, use the output from `node public-config.mjs` or the manual example below. Replace the example path with the absolute path to your checkout. Make sure the client can find both node and python3 on PATH. This server needs neither setup.mjs nor a credential.

```json
{
  "mcpServers": {
    "pullprice-public": {
      "command": "node",
      "args": ["/absolute/path/to/pullprice-examples/mcp/public-server.mjs"]
    }
  }
}
```

Try asking “Use lookupPublicCard to list both MST001 products from fab-part-the-mistveil. Show each product ID, USD market price, date and source. Leave unavailable prices blank.”

Tool arguments for this lookup are `{"edition":"fab-part-the-mistveil","by":"number","value":"MST001"}`. Only the set code goes to PullPrice. The server downloads a public checklist and filters locally. Results include the total match count and up to ten products. Follow `nextPage` by passing `page` to the tool or appending a page number to the command. A null next page ends the list.

### Confirm a result in the same session

Ask the connected agent to search for `Charizard` by name in `pokemon-151`, then look up product `517045` in that set. The public server can answer the second lookup from the validated search results. Confirm the printed number, finish and date before quoting the price.

Within one running server, overlapping automatic comparisons can share a checklist download for the same set and ordered product IDs on the same UTC date. Each comparison validates its own results. A later batch starts a new download once that read finishes. Explicit single-set batches always request a fresh checklist.

For single-card searches the public server keeps up to six successful, nonempty results in local memory for up to 60 seconds or until the UTC date changes. Repeat searches, pagination and exact product IDs already in a matching set can reuse those rows. A product missing from a prior search still gets a fresh lookup. Restarting the server clears all results. Each standalone `node public-client.mjs` command starts its own session.

Divide `marketUsdCents` by 100 for USD. A null amount means the row lacked a qualifying market price with a known printing dated within seven days. Keep the price date (`asOf`) separate from the lookup date (`checkedUTC`). A feed failure returns an error, while a successful search can have zero matches.

Open a result’s `preview` link to [try the selected product](https://api.pull-price.com/try?via=github&product=517045) and see its history request. For other sets, watchlists and history use the authenticated server below.

## Try without a key

Use Node.js 22.12 or later and npm. From a fresh checkout of this repository on macOS or Linux, run

```sh
cd mcp
npm ci --ignore-scripts
node setup.mjs
```

The setup script downloads the [PullPrice server](https://api.pull-price.com/agents/pullprice-mcp.mjs?version=1.5.0), checks its SHA-256 against version 1.5.0 and refuses to overwrite an existing copy. A repeat run verifies an identical local copy without downloading. If the file differs, setup stops. Review the downloaded source. To upgrade, use a fresh checkout and repeat setup there. Keep the original folder until you verify the new one.

### Check an exact finish before quoting

In the keyed MCP server v1.5.0, use this input for `getCurrentQuotes`. First confirm the product ID, card UUID and finish with the owner. For multiple cards, include one entry per distinct product. The connector compares each entry locally, even when the API returns results in a different order.

```json
{
  "tcgplayer_ids": [517045],
  "expected_printings": [
    {"tcgplayerProductId": 517045, "id": "b1b6bda2-caae-44bb-82c8-36b77d75905f", "printing": "Holofoil"}
  ]
}
```

Use a price for a specific finish only when `match` is `confirmed` and `status` is `quoted`. A UUID or finish mismatch returns `printing_mismatch` with a null price. Check `nextStep` on excluded rows and `missingNextStep` for unknown IDs. Without expected printings the connector returns headline quotes only. See the [identifier guide](https://api.pull-price.com/agents#identify) before resolving a title or collector number.

Run `node --test printing.test.mjs` after setup for an offline test of single and mixed batches.

```sh
node client.mjs
```

The client starts the local server, calls `estimateBatchHistory` twice and closes the connection. No AI model or model subscription is required. Each workload includes one plan check per refresh. At 30 refreshes per month these were the live estimates on December 29, 2026.

| Products | History | Calls/month | Lowest fitting plan | USD/month |
| ---: | ---: | ---: | --- | ---: |
| 2 | 30 days | 60 | Free | 0 |
| 10 | 90 days | 60 | Hobby | 7.99 |

[Estimate your own workload](https://api.pull-price.com/v1/estimate?products=10&refreshes=30&days=90) or [read the batch limits](https://api.pull-price.com/agents#history-limits). Running the example never starts a subscription.

## Recover from a failed tool call

The example client exits with a nonzero status on failure. Keep standard output for JSON and read the guidance on standard error. The client never retries automatically.

- **Key rejected** — Check `PULLPRICE_KEY` in your local environment. Keep credentials out of prompts and logs.
- **History batch too large** — Split the saved pairs to fit your [plan limits](https://api.pull-price.com/agents#history-limits). The suggested estimate command uses your card count and requested days. Replace the middle number, 30, with your expected refreshes per month.
- **Usage limit** — Respect the minimum wait when shown. Check monthly usage before resuming. A depleted monthly quota requires waiting for the quota reset.
- **Unverified response** — Keep prices blank and check [service status](https://api.pull-price.com/v1/status).

## Estimate a custom workload

Pass the count of distinct TCGplayer product IDs (1–1,000,000), refreshes per calendar month (1–744) and days of history per refresh (1–90), in that order. No API key is required.

~~~sh
node client.mjs estimate 10 30 90
node client.mjs estimate 1000 60 30
~~~

The JSON response compares monthly calls, price and history limits across all plans. A null `plan` means none fits. This assumes full batches and one plan check per refresh. Budget separately for search, quotes, retries and other traffic. The estimate does not check how many days of observations exist for a particular card.

## Search and confirm a printing

[Get a free API key](https://api.pull-price.com/signup?via=github) and set `PULLPRICE_KEY` in your local environment. Keep it out of chat, command arguments and source files. Run one of these examples.

```sh
node client.mjs charizard
node client.mjs cloud
node client.mjs nuu
```

Each command uses one `searchCards` request. Check the name, set, collector number, rarity and card link. A single collector number can have several matches. Choose a result with a numeric `tcgplayerProductId` and copy its PullPrice `id`. For example, if Charizard ex 199/165 from SV 151 has the following ID, run

```sh
node client.mjs charizard b1b6bda2-caae-44bb-82c8-36b77d75905f
```

This repeats the search and calls `getCurrentQuotes` once for the selected product. Check the returned printing and `asOf` date. Only market quotes up to seven days old qualify. Missing, excluded and mismatched cards return a null price. If the API selects another card sharing the product ID, the example reports `printing_mismatch`.

## Refresh a watchlist in one request

After checking a search result, save its two public identifiers together as `tcgplayerProductId:id`. Use a colon between the numeric product ID and PullPrice card UUID. These examples refresh Charizard ex 199/165 and Nuu, Alluring Desire MST001 on the [Free plan](https://api.pull-price.com/signup?via=github). Set `PULLPRICE_KEY` locally first.

~~~sh
node client.mjs watch 517045:b1b6bda2-caae-44bb-82c8-36b77d75905f 551458:68c81f5d-d6ae-465b-930a-6d7f7bc9baf2
node client.mjs watch 517045:b1b6bda2-caae-44bb-82c8-36b77d75905f 551458:68c81f5d-d6ae-465b-930a-6d7f7bc9baf2 --days 7
~~~

The two-ID format follows the current headline finish. To keep the finish fixed across refreshes, [generate a watch command from the card URL](#get-a-market-quote-or-price-history-from-a-card-link). Confirm the finish on the card first.

Each command makes one batch request and returns `data` in your input order. It skips the search step. Supply distinct product IDs and distinct card UUIDs.

- Without `--days`, request up to 100 current USD market prices. Use only rows with `status` equal to `quoted`. Show the printing, price, `asOf`, source and link. Prices older than seven days are excluded.
- With `--days` from 1 to 90, get dated summaries of observed daily averages, which can include listings. Check `days`, `windowLimited` and each row’s `summary.observedCount`. Free covers two cards and up to 30 days. [Hobby](https://api.pull-price.com/signup?plan=hobby&via=github) covers ten cards and up to 90 days. [Check larger batch limits](https://api.pull-price.com/agents#history-limits) before running. The client never splits a batch or changes your plan.

If a product points to a different card UUID, the client returns `printing_mismatch` and withholds its price or summary. Search again and review the printing before replacing a saved pair. Treat missing and excluded prices as unknown. An empty history is not a zero price.

### How much is my watchlist worth using only today's prices?

Pass `--max-age-days 0` to accept only USD market prices dated today in UTC. Choose a whole number from 0 to 7 for a different cutoff. The default is 7. Use this option only for quotes. Use `--days` separately for history.

~~~sh
node client.mjs watch 517045:b1b6bda2-caae-44bb-82c8-36b77d75905f 551458:68c81f5d-d6ae-465b-930a-6d7f7bc9baf2 --max-age-days 0
~~~

The client computes `valuation` from the same response, counting one copy per confirmed pair. Divide `subtotalUsdCents` by 100 for dollars only when it has a value. Include the count priced out of the count requested.

| Coverage | What to report |
| --- | --- |
| `complete` | All requested printings qualified. Include each quote date. |
| `partial` | Give the subtotal for the priced cards. Identify exclusions using the individual statuses. |
| `unpriced` | No eligible quotes. The subtotal is null. |

For example, on December 29, 2026 the same-day check priced one of these two cards at $304.31. The seven-day check priced both for $304.62. The $0.31 difference came from including another card. It does not measure a market move.

### Chart multiple confirmed printings in one request

Add `--view observations` to a history watch. This skips repeat searches and requests both cards together. Omit the view for compact summaries.

```sh
node client.mjs watch 517045:b1b6bda2-caae-44bb-82c8-36b77d75905f 551458:68c81f5d-d6ae-465b-930a-6d7f7bc9baf2 --days 14 --view observations
```

Match rows to your saved identifiers. Plot each card’s `observations` by date using `avg` in USD. Keep gaps and align series by date, since different cards can have different observation dates. An empty array means no observed average in the window. A null series means the product was missing or the printing did not match.

### Why are there fewer observations than days?

For each printing in the compressed TCGplayer history, PullPrice saves the first reading of the month and then records a point when the tracked price or low changes. An unchanged price can carry forward. A change in the low alone can produce another point with the same average.

For example, the Nuu watchlist check on December 29, 2026 returned four recorded points in a 30-day window ending December 28. An agent can say “Four prices were recorded in the 30-day window.” That count alone cannot tell you how many times the feed refreshed, how many sales happened or how many days the market price moved. Use the current quote’s `asOf` to report its age and [check feed status](https://api.pull-price.com/v1/status) separately.

## Get 1 to 90 days of price history

After confirming the card ID, add a window in days. The first command returns a compact summary for an agent. The second returns dated points for a chart.

```sh
node client.mjs charizard b1b6bda2-caae-44bb-82c8-36b77d75905f 30
node client.mjs charizard b1b6bda2-caae-44bb-82c8-36b77d75905f 90 observations
```

Each command uses one search and one history request. Free returns up to 30 days. [Hobby](https://api.pull-price.com/signup?plan=hobby&via=github) and higher plans support up to 90. A 90-day request on Free reports `requestedDays: 90`, `days: 30` and `windowLimited: true`. It never upgrades the account.

The summary includes the first, last, lowest and highest observed daily USD averages with dates. These averages can include listings. Use the quote command above for a current market price. The date range includes carried days, so check `history.summary.observedCount` or `history.observations` for actual observations. Preserve gaps when charting. A missing product or printing mismatch returns null history.

## Search by full title before pagination

For titles beginning with a hyphen, put the title last after `--`, as in `node client.mjs exact --game force-of-will -- "-(R/10)LN(R/10) = 1/E (Full Art)"`.

Keep punctuation as printed, including the @ in Pikari @Ignister and the unspaced slashes in Madoka//Dub. For Magic’s two blank titles, copy the exact number of underscores. Five and six select different printings.

Use MCP v1.5.0 and the `exact` command to send the complete title as `exact_name`. The API ignores case and keeps punctuation and variant labels. Never combine it with `q`. The same title can still identify multiple printings.

```sh
node client.mjs exact X --game magic
node client.mjs exact "Fire // Ice" --game magic --set dmr-17670 --number 215
node client.mjs exact N --game pokemon-japan --page 2
```

Verify the set and number before appending `--id CARD_UUID` to the same command for a quote. Add `--days 30` for history. Keep the page and filters unchanged. Use `title` below for older servers.

## Match a long or split card title

After setup, use `title` with your key in the environment when the printed catalog name includes punctuation or exceeds six words. Copy the exact spelling, capitalization and punctuation from PullPrice. Run these examples inside `mcp`.

```sh
node client.mjs title "Zombie (0019) // Goblin Double-Sided Token" --game magic --set cmm-23020 --number "19 // 27"
node client.mjs title "Millennium Falcon - Get Out And Push (Hyperspace Foil)" --game star-wars-unlimited --set jtl-23956 --number 983
node client.mjs title "Alice of Light // Alice of Shadow" --game force-of-will --set bfa-1781 --number 'BFA-076/*'
node client.mjs title "Amagase Muyu, Code 2434" --game wixoss --set wxdi-cp01-23371 --number 'WXDi-CP01-045[EN]'
node client.mjs title "Goro*" --game universus --set mkx-2272 --number 37
```

The client sends up to six words and your filters to `searchCards`. It checks the full title and supplied filters locally on one page of five candidates. `candidateTotal` counts all candidates before that check. An empty page can have additional matches. Follow `nextPage` with `--page 2` and narrow by set or number if you reach page 20. For numbers with brackets, plus signs, pipes, parentheses, underscores, colons or asterisks, v1.5.0 filters by the literal number before pagination. The client checks the entire number again on the returned page. With the older v1.2.0 server these symbols are filtered locally only. Check `numberFilter` for `local`, `server` or `none`. Include the set to narrow the results. Unsupported characters cause an error before search. For partial names, use `search` below.

Confirm the printing, number and product ID. Repeat the same command and page with `--id CARD_UUID` to request a market quote, or add `--days 30` for history. The client checks the title again before requesting either. A listing alone can yield `not_market` with a blank price. Never include private text or credentials in card arguments.

## Search your own catalog

With your key set, pass a card name (3–80 characters, up to six words) and game code. Use only card details. Keep prompts and credentials out of the query. Narrow by exact set code and collector number, preserving leading zeros.

~~~sh
node client.mjs search "Charizard ex" --game pokemon
node client.mjs search "Charizard ex" --game pokemon --set mew-23237 --number 199/165
node client.mjs search "Cloud" --game magic --set fin-24219 --number 10
node client.mjs search "Nuu" --game flesh-blood-tcg --set mst-23476 --number MST001
node client.mjs search "Yone #181*/167" --game riftbound-league-of-legends-trad --set rad-24819
~~~

In the Yone example, keep the star in `181*/167`. The search sends `q=Yone` and `collector_number=181*/167`. Dropping the star selects a different printing.

Search returns up to five candidates. If `nextPage` is present and non-null, repeat the same search with `--page` and that number. Keep all filters and the page when confirming. Choose by printing details and card link. If you confirm the Charizard printing from the earlier example, these commands fetch its quote and history.

~~~sh
node client.mjs search "Charizard ex" --game pokemon --set mew-23237 --number 199/165 --id b1b6bda2-caae-44bb-82c8-36b77d75905f
node client.mjs search "Charizard ex" --game pokemon --set mew-23237 --number 199/165 --id b1b6bda2-caae-44bb-82c8-36b77d75905f --days 30 --view observations
~~~

Each confirmed command repeats the search and checks the selected card is still on that page before spending a second call. Use `--days` with any integer from 1 through 90 for history. The default history view is `summary`.

Run `node client.mjs --help` for syntax or `node --test workflow.test.mjs` for offline tests. For agent configuration see the [MCP guide](https://api.pull-price.com/agents#mcp) and [OpenAPI schema](https://api.pull-price.com/agents/openapi.json).

## Identify a card from a PullPrice link

After [connecting the public server](#connect-an-agent-over-stdio), ask “Use resolvePublicCardLinks on these two Dodrio links. Show me the sets and finishes before looking up either price.” The cards share the number 085/165. Their histories belong to different products.

Pass this JSON to `resolvePublicCardLinks` on the public server. No API key is needed.

```json
{"urls":["https://pull-price.com/cards/pokemon/prize-pack-series-cards-22880/dodrio-085-165-cosmos-holo-085-165","https://pull-price.com/cards/pokemon/mew-23237/dodrio-085-165"]}
```

To try the same request from the mcp directory with Node.js 22.12+ and no API key, run

```sh
npm ci --ignore-scripts
node public-client.mjs links https://pull-price.com/cards/pokemon/prize-pack-series-cards-22880/dodrio-085-165-cosmos-holo-085-165 https://pull-price.com/cards/pokemon/mew-23237/dodrio-085-165
```

The server reads each public card page once, dropping query strings and fragments and rejecting redirects. It returns the original product and card IDs in order. It never follows a related printing. A missing finish stays unknown. Preview links let you check for history and do not guarantee a price.

For this pair, confirm Prize Pack Series Cards (565454) and Scarlet & Violet 151 (516654). Pass the returned `comparisonLookup` to `lookupPublicCards` or run `node public-client.mjs auto batch 565454 516654`. For a single card, pass its `lookup` to `lookupPublicCard`. Match the returned product ID and finish before reporting any dated USD price. A null price is unavailable.

## Check One Piece and Yu-Gi-Oh links with MCP

From the mcp directory after setup, compare Nami across two sets with Dark Magician of Chaos. For a stand-alone script, [download the Node.js example](../card-link.md#check-one-piece-and-yu-gi-oh-market-prices).

```sh
node public-client.mjs prices \
  https://pull-price.com/cards/onepiece/OP-05/nami-sp-op01-016 \
  https://pull-price.com/cards/onepiece/OP-09/nami-sp-op08-106 \
  https://pull-price.com/cards/yugioh/ioc-237/dark-magician-of-chaos-ioc-065
```

Expect product IDs 527035, 596918 and 23152 in order. For cards outside the seven checklists, the server reads each card’s own dated TCGplayer market price. Use `market.source` to cite that page. A listing or an ambiguous match gives no market amount. For three to ten verified cards, signup opens without a selection. Keep the returned `apiWatch` commands to refresh the whole batch after confirming the finishes.

## Check market prices from card URLs in one call

Have an exact PullPrice card link from search? With Node.js 22.12+ and Python 3.10+ installed, run these commands from the `mcp` directory. No API key is required.

```sh
npm ci --ignore-scripts
node public-client.mjs prices https://pull-price.com/cards/pokemon/prize-pack-series-cards-22880/dodrio-085-165-cosmos-holo-085-165 https://pull-price.com/cards/pokemon/mew-23237/dodrio-085-165
```

For an MCP client, call `resolvePublicCardLinks` with one to ten distinct card URLs and `includeMarket` enabled.

```json
{"urls":["https://pull-price.com/cards/pokemon/prize-pack-series-cards-22880/dodrio-085-165-cosmos-holo-085-165","https://pull-price.com/cards/pokemon/mew-23237/dodrio-085-165"],"includeMarket":true}
```

Both cards say 085/165. Check each set, product ID and finish separately. For each `cards[]` entry, use `market.marketUsdCents` only when `market.status` is `quoted`. Divide by 100 for USD. Cite the card URL, `market.source` and `market.asOf`. The checklist check date is `market.checkedUTC`. A quote can be up to seven days old.

The server reads up to two card pages at a time and downloads one checklist per eligible set. For these seven sets it requires a matching checklist quote. Other games and sets use the dated card page. It checks the URL, product ID, collector number and printing. The seven sets cover Pokémon Prize Pack Series, 151 and Scarlet & Violet, Magic Final Fantasy and Foundations, and Flesh and Blood Part the Mistveil and Welcome to Rathe.

- `not_market` and `too_old` leave the amount null. Never count null as zero.
- For `identity_mismatch` or `unverified_or_unsupported`, check the printing manually. For `checklist_unavailable`, try again later.
- For more sets or ongoing price history, open the returned preview and confirm the card before using `apiWatch` with a [free API key](https://api.pull-price.com/signup?via=github). Keep credentials local.

Omit `includeMarket` or use the `links` command for identity only.

## Get a market quote or price history from a card link

Found a card in search outside the seven free checklists? From the `mcp` directory after installing dependencies, try these two Yu-Gi-Oh! cards from Invasion of Chaos.

```sh
node public-client.mjs links \
  https://pull-price.com/cards/yugioh/ioc-237/dark-magician-of-chaos-ioc-065 \
  https://pull-price.com/cards/yugioh/ioc-237/chaos-emperor-dragon-envoy-of-the-end-ioc-000
```

The public server checks the links without a key. Confirm Dark Magician of Chaos (IOC-065, product 23152) and Chaos Emperor Dragon (IOC-000, product 23087) in that order. Check each headline finish against your copy. Open `comparisonPreview` to [try both histories in a browser](https://api.pull-price.com/try?via=github&product=23152&compare=23087).

For your own integration, [set up the authenticated server](#try-without-a-key), use the returned `apiWatch.signup` link to [get a free key for the selected cards](https://api.pull-price.com/try?via=github&product=23152&compare=23087#selected-api) and set `PULLPRICE_KEY` locally. Never paste a key into chat. After confirming the cards, choose **one** command from the returned `apiWatch` object. Each uses one API call for the pair.

| Field | What you get |
| --- | --- |
| `apiWatch.quotes` | A USD market quote for each qualifying product up to seven days old. Only count rows marked `quoted`. |
| `apiWatch.history` | A 30-day summary of recorded prices. Daily averages can include listings. Check the observed count and dates before reporting a trend. |

Each generated command saves the TCGplayer product ID, PullPrice card UUID and headline finish. Use the client and public server from the same checkout. Keep the `:f-` suffix on every pair. It encodes the exact finish as unpadded Base64URL of UTF-8 text and stays local. Older two-ID commands still follow the headline finish. Mixing both formats in one batch fails before the request.

A different UUID yields `printing_mismatch`. If the IDs match but the headline finish changes or disappears, the client returns `finish_mismatch` and `expectedPrinting`. It withholds that card’s quote and history and excludes it from the subtotal. Check the card again before replacing the saved command. Leave missing prices blank. If `apiWatch` is absent, check the [card finder](https://api.pull-price.com/find) manually before requesting prices.

## Read a dated Cardmarket trend in euros

From the mcp folder, run this public lookup without an API key.

```sh
node public-client.mjs regional https://pull-price.com/cards/magic/sld-2576/plains-godzilla-lands-63 https://pull-price.com/cards/pokemon-japan/sm2l-23678/tapu-lele-gx-057-050-057-050
```

Call `resolvePublicCardLinks` with `includeRegional` enabled and up to ten exact links.

```json
{"urls":["https://pull-price.com/cards/magic/sld-2576/plains-godzilla-lands-63"],"includeRegional":true}
```

Read `cards[].regional`. Cite the source URL, Cardmarket product ID, scope and asOf date. Divide cents by 100 for EUR. A product trend can cover multiple languages. Null means no verified trend. Keep these references separate from US prices, sales and offers. For a regular sync use [the API](https://api.pull-price.com/docs#regional) and read regionalQuote.
