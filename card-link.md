# Get a TCGplayer product ID from a PullPrice card link

Two Pokémon cards can both say **Dodrio 085/165** and **Holofoil**. Which price belongs in your collection? Check the set on the card. [Prize Pack Cosmos Holo](https://pull-price.com/cards/pokemon/prize-pack-series-cards-22880/dodrio-085-165-cosmos-holo-085-165) is product **565454**. [Scarlet & Violet 151](https://pull-price.com/cards/pokemon/mew-23237/dodrio-085-165) is **516654**.

[Compare their price histories](https://api.pull-price.com/try?via=github&product=565454&compare=516654) without a key. Prefer the browser? Paste one link into the [card finder](https://api.pull-price.com/find).

## Save card links as a Python inventory

Use [card_links.py](card_links.py) with Python 3.10 or later. The script reads one or two public PullPrice pages across games, including sets outside the seven sample checklists. No packages, API key or account are needed to identify the cards.

For example, the star in `181*/167` distinguishes two Riftbound Yone foils. Use clean URLs in your shell. Run these commands from the examples directory in Bash or Zsh.

```sh
signature='https://pull-price.com/cards/riftbound-league-of-legends-trad/rad-24819/yone-blademaster-heartsteel-signature-181-167'
showcase='https://pull-price.com/cards/riftbound-league-of-legends-trad/rad-24819/yone-blademaster-showcase-181-167'
python3 card_links.py "$signature" "$showcase"
```

| Printed number | TCGplayer product ID | Finish |
| --- | ---: | --- |
| `181*/167` | 724662 | Foil |
| `181/167` | 721354 | Foil |

Check the name, set, number, product ID and finish against your cards. [Preview the two histories](https://api.pull-price.com/try?via=github&product=724662&compare=721354) or follow the returned `preview` link. The preview form lets you check availability. A page match alone says nothing about the price.

```sh
python3 card_links.py "$signature" "$showcase" --save yone.json
```

The new file holds one copy per card in input order and works with both Python clients below. The command leaves existing files untouched. It sends only the card paths to pull-price.com, drops query strings and fragments and refuses redirects. If either card lacks its own confirmed finish or product ID, neither is saved. Omit `--save` to inspect `missing_product`, `missing_printing` or `related_card`. A related product has its own history.

## Keep both cards outside the sample sets

Run this from the repository root without a key to compare two Yu-Gi-Oh! Unlimited printings from Invasion of Chaos.

```sh
python3 quickstart.py --links \
  https://pull-price.com/cards/yugioh/ioc-237/dark-magician-of-chaos-ioc-065 \
  https://pull-price.com/cards/yugioh/ioc-237/chaos-emperor-dragon-envoy-of-the-end-ioc-000
```

Check `cards` for Dark Magician of Chaos (23152) and Chaos Emperor Dragon (23087), then [preview the pair](https://api.pull-price.com/try?via=github&product=23152&compare=23087#selected-api). When either card falls outside the seven checklists, `status` is `outside_sample`. Both identities are retained and `products` is empty. Treat prices as unknown.

Open `api.signup` to get a key with those cards selected. Keep the key in your local environment as `PULLPRICE_KEY`, out of chat and URLs. Run the returned `api.prices` or `api.history` command unchanged. Each uses one authenticated batch without fetching the pages again. The command pins the selected printings and rejects a changed finish.

Report USD prices with `asOf` only for `quoted`. The history command requests 30 days of observed daily averages. Use only `ok` results and leave gaps blank. Averages can include listings.

### What if a card has no confirmed finish?

If a link lacks a product ID or finish, or points to a related printing, `quickstart.py --links` exits with code 1. It writes a JSON report to stderr with `status` set to `unconfirmed_printing`. Read `selection` in input order. Each entry gives the one-based position, status and reason. Other errors may be plain text.

For example, if the second card has `missing_printing`, leave its value unknown. Confirm the finish in the [finder](https://api.pull-price.com/find) or retry the first link alone if it was `identified`. No price or signup command is returned for an unconfirmed pair. Never substitute a related printing or enter a zero.

## Request prices or history directly from card URLs

Have a PullPrice link from search? Use one or two full card URLs, even outside the seven free checklists. The commands below use the Yone links above. Skip the file save. Keep [card_links.py](card_links.py), [pullprice.py](pullprice.py), [uuid_prices.py](uuid_prices.py) and [uuid_history.py](uuid_history.py) together. Set `PULLPRICE_KEY` locally. Never paste a key into a chat or URL.

```sh
python3 card_links.py --prices "$signature" "$showcase"
python3 card_links.py --history 30 "$signature" "$showcase"
```

Each command reads each public page once, then makes one authenticated batch request if both printings are identified. Without a key, the command exits with a preview link for the same selection. Omit both flags for public identity JSON.

**For agents** match `cards` to `prices` or `history` by `cardId`. Cite the returned card URL, set, collector number and printing. Report `priceUSD` with `asOf` only for `quoted`. For history, request 1–90 days and check `days` and `windowLimited` for the actual plan window. Use points only for `ok`. Distinguish observed days from carried values. A daily average is not a sale. Preserve unavailable values as unknown.

## Refresh prices from the saved file

[Get a free API key](https://api.pull-price.com/signup?via=github) and set `PULLPRICE_KEY` locally for the following requests. Keep [pullprice.py](pullprice.py), [uuid_prices.py](uuid_prices.py) and [uuid_history.py](uuid_history.py) together.

```sh
python3 uuid_prices.py --inventory yone.json
python3 uuid_history.py --inventory yone.json --days 7 --observed-only
```

Use `priceUSD` only when the [price check](uuid-prices.md) returns `quoted`. Keep missing days blank. The [history client](uuid-history.md) reports daily averages that may include listing prices. Reuse the file for subsequent refreshes to avoid rereading card pages.

## Compare Magic retail prices by language and finish

[Spanish Gala Greeters #460](https://pull-price.com/cards/magic/ump-1163/gala-greeters-spanish-460) and [Korean Gala Greeters #457](https://pull-price.com/cards/magic/ump-1163/gala-greeters-korean-457) are different foil printings. On December 29, 2026, the Spanish page listed Card Kingdom at $17.99 and Mana Pool at $25.00. The Korean page listed Card Kingdom at $79.99. A missing store has no verified value for that printing.

From the examples directory with Python 3.10+, check one or two public Magic pages without an account.

```sh
python3 card_links.py --retail https://pull-price.com/cards/magic/ump-1163/gala-greeters-spanish-460 https://pull-price.com/cards/magic/ump-1163/gala-greeters-korean-457
```

The script compares structured references with the visible table. For `retail_only`, read `retailReference.language`, `asOf` and each store’s finish. Divide `retailUsdCents` by 100 for USD. For `no_retail_reference`, leave values blank. Conflicting data stops the whole comparison. Only selected Magic printings have [reviewed retail coverage](https://api.pull-price.com/docs#retail).

Keep dated store prices out of market charts, collection values and alerts. They do not establish stock, condition or completed sales. [Use the same check in MCP](mcp/README.md#compare-magic-retail-prices-by-language-and-finish).

## Check One Piece and Yu-Gi-Oh market prices

Download [card-link.mjs](https://api.pull-price.com/examples/card-link.mjs). Run this in a terminal with Node.js 20 or later. No packages or key required.

```sh
node card-link.mjs --prices \
  https://pull-price.com/cards/onepiece/OP-05/nami-sp-op01-016 \
  https://pull-price.com/cards/onepiece/OP-09/nami-sp-op08-106 \
  https://pull-price.com/cards/yugioh/ioc-237/dark-magician-of-chaos-ioc-065
```

Check the two Nami printings against IDs 527035 and 596918, then Dark Magician of Chaos against 23152. Confirm the set, number and headline finish. Use one to ten distinct card links. The script reads up to two pages at a time and preserves input order. If any identity fails, no batch is returned.

For each card, divide `market.marketUsdCents` by 100 only when `market.status` is `quoted`. Cite `market.source` and `market.asOf`. Only dated TCGplayer market prices up to seven UTC days old qualify. Asking prices, related printings and missing quotes stay blank. For recurring updates, keep the IDs and use the batch API below.

## Identify one or two cards without an API key

Save [card-link.mjs](card-link.mjs) and [inventory.mjs](inventory.mjs) to the same folder. Use Node.js 20 or newer. No packages are required. Run these commands in Bash or Zsh.

```sh
prize='https://pull-price.com/cards/pokemon/prize-pack-series-cards-22880/dodrio-085-165-cosmos-holo-085-165'
base='https://pull-price.com/cards/pokemon/mew-23237/dodrio-085-165'
node card-link.mjs "$prize" "$base"
```

Pass just one URL for a single card. The script reads the public product data on each page and returns JSON. It removes query parameters and fragments before requesting a page and refuses redirects. Use a clean link to keep private parameters out of your shell history.

| Field | How to use it |
| --- | --- |
| `url` | Cite the exact card page. |
| `setName`, `number`, `printing` | Confirm the edition and finish. The headline finish may differ from the copy you own. |
| `productId` | Request quotes by TCGplayer ID. |
| `cardId` | Keep the PullPrice UUID to detect changes in the product mapping. |
| `preview`, `comparisonPreview` | Open a history form for one or both products. A link does not guarantee any observations. |

For an agent, show the candidate IDs and set names and ask which copies the user owns. A related printing has separate history. When a page points to another printing, the script withholds its preview and inventory row. A missing headline finish also blocks inventory export. If identity checks fail, use the [finder](https://api.pull-price.com/find) to inspect the original card.

## Refresh both market prices in one API call

For this example, assume you confirmed one copy of each headline finish. Create a **new** file and [review the quantities](inventory.md#use-your-own-data) before pricing it.

```sh
node card-link.mjs --inventory "$prize" "$base" > dodrio.json
```

[Get a free API key](https://api.pull-price.com/signup?via=github) and set `PULLPRICE_KEY` in your server environment. Keep the key out of the JSON. For subsequent refreshes, reuse the saved IDs and run only this command.

```sh
node inventory.mjs dodrio.json
```

Read each line’s `status` before using `unitCents`. Only market prices up to seven days old qualify. A changed UUID or finish excludes that row from the subtotal. Show `quotedCopies` and `excludedCopies` alongside the amount. For a larger collection, use the [batch inventory example](inventory.md) with confirmed IDs.
