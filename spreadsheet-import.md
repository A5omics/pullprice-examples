# Price a trading card spreadsheet by TCGplayer product ID

Keep the layout of your Excel or Google Sheets inventory. Export a UTF-8 comma-separated CSV and choose the columns for product, quantity and finish. The [converter](spreadsheet_import.py) reads product IDs and direct TCGplayer product links locally. It leaves names, notes, storage locations and other columns out of the new file.

## Use the browser for two columns

1. Copy up to 500 rows of TCGplayer product IDs or direct product links and the adjacent quantities. Leave the header out.
2. Open [Price cards from a spreadsheet](https://api.pull-price.com/examples#spreadsheet) and paste. Duplicate IDs combine locally. **Download combined CSV** saves the cleaned inputs without prices.
3. Choose up to two products and select **Calculate value** for a keyless chart. Chart values can include asking prices.
4. For the full export select **Review market CSV**. This sends all combined IDs and quantities to PullPrice. Check the request count and use the key link in the review tab if needed. Enter the key only in the password field on api.pull-price.com and select **Download market CSV**.

The market file uses each product’s headline printing and includes only USD market prices dated today or up to seven UTC days ago. Read the status column for blank values. Use the Python route below to keep quantities on your device or check requested finishes.

## Try the five-row spreadsheet

Use Python 3.10 or newer with Git. Run `python3 --version` first. If that shows 3.9, use a newer interpreter such as `python3.13` throughout. No packages or key are needed for the preview.

```sh
git clone --depth 1 https://github.com/A5omics/pullprice-examples.git
cd pullprice-examples
python3 spreadsheet_import.py spreadsheet-example.csv --product Product --quantity Copies --finish Variant -o prepared.csv
python3 sample_inventory.py prepared.csv
```

The [sample spreadsheet](spreadsheet-example.csv) has Charizard ex in two binders. Its product link and numeric ID both resolve to 517045, so the converter combines those rows into three Holofoil copies. The two Nuu variants have different product IDs and stay separate.

| Product | TCGplayer ID | Finish | Copies | January 1, 2027 market USD per copy |
| --- | ---: | --- | ---: | ---: |
| Charizard ex | 517045 | Holofoil | 3 | $302.36 |
| Cloud, Midgar Mercenary | 630870 | Normal | 2 | $23.76 |
| Nuu, Alluring Desire | 551458 | Normal | 8 | $0.31 |
| Nuu, Alluring Desire (Marvel) | 543928 | Cold Foil | 1 | $93.48 |

On January 1, the [public checklists](https://api.pull-price.com/prices/pokemon-151) and the [quotes API](https://api.pull-price.com/docs#quotes) agreed on all 14 copies at **$1,050.56 USD**. Prices change. Check today’s `pricedCopies`, `unpricedCopies` and `asOf` before using any subtotal.

The preview downloads public checklists for up to ten distinct products across seven sample sets. Only the set downloads leave your machine. A status of `outside_sample` says nothing about availability in the full API.

## Use your own columns

Keep your private files outside the checkout. For a CSV with headers `TCGplayer Product ID`, `Qty`, `Finish` and other columns, check the file offline first.

```sh
python3 spreadsheet_import.py ../stock.csv --product "TCGplayer Product ID" --quantity Qty --finish Finish
```

Read the counts and `inventoryCallsBeforeRetries`. To save, repeat with `-o ../reviewed.csv`. The converter refuses to replace existing files. Fix any reported lines before continuing. One invalid row stops the entire export.

- Confirm the identifier is a TCGplayer **product ID**. A bare SKU number can look identical. A collector number alone also cannot identify a product. [Start with set and collector number](README.md#convert-set-and-collector-numbers-to-tcgplayer-product-ids) if needed.
- For links, select the column containing the actual HTTPS product URL. Hyperlink display text is insufficient. URL filters and tracking parameters are ignored.
- Use `--one-each` instead of `--quantity Qty` only if every row represents one copy. Positive integer quantities are limited to one million per combined product and finish.
- Use `--headline` instead of `--finish Finish` only if the headline printing is acceptable. A blank finish in a selected column stops conversion. Condition, language, grading and storage locations do not create separate price groups.
- A finish label checks the headline printing. A mismatch stays unpriced. [Request an exact finish](README.md#price-foil-and-reverse-holo-cards-by-exact-finish) for a different variant.

## Refresh the full inventory

[Get a free Python API key](https://api.pull-price.com/signup?via=gh-python) and set `PULLPRICE_KEY` privately in your environment. Keep it out of your CSV and shell history. The first command estimates usage offline. The second sends distinct product IDs to PullPrice in batches of up to 100 and keeps quantities local.

```sh
python3 watchlist.py ../reviewed.csv --check --days 30
python3 watchlist.py ../reviewed.csv --inventory -o ../market.csv
```

For the included sample use `prepared.csv` in place of `../reviewed.csv`. The four products use one quote request before retries. Inspect `status` and `as_of` on each output row. A blank `line_usd` indicates an exclusion. Keep it blank and report excluded copies alongside the subtotal. For a daily job, [estimate the monthly requests](https://api.pull-price.com/pricing/estimate) and choose a new output filename each day.
