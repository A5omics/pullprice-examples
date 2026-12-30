# Get a TCGplayer product ID from a PullPrice card link

Two Pokémon cards can both say **Dodrio 085/165** and **Holofoil**. Which price belongs in your collection? Check the set on the card. [Prize Pack Cosmos Holo](https://pull-price.com/cards/pokemon/prize-pack-series-cards-22880/dodrio-085-165-cosmos-holo-085-165) is product **565454**. [Scarlet & Violet 151](https://pull-price.com/cards/pokemon/mew-23237/dodrio-085-165) is **516654**.

[Compare their price histories](https://api.pull-price.com/try?via=github&product=565454&compare=516654) without a key. Prefer the browser? Paste one link into the [card finder](https://api.pull-price.com/find).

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
