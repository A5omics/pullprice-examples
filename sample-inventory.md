# Price a Pokémon, Magic or Flesh and Blood collection from CSV

Check a small inventory with Python 3.10+ and no API key. The sample uses Charizard ex, Cloud, two Nuu printings and Fireball. It downloads public price lists and matches your rows on your computer. No packages required.

```sh
git clone --depth 1 https://github.com/A5omics/pullprice-examples.git
cd pullprice-examples
python3 market_coverage.py --sample
```

The offline example reads [a December 29, 2026 export](snapshots/inventory-2026-12-29.csv). It multiplies each verified market amount by its quantity. Four rows cover 14 of 15 copies for **$1,057.67** (`market_subtotal_usd_cents` is 105767). Fireball has a EUR trend only, so `market_total_usd_cents` is null. No file upload, key or network call is needed after cloning. These are historical sample prices.

To check the same products against today's public checklists, run this command.

```sh
python3 sample_inventory.py inventory.csv
```

The [sample inventory](inventory.csv) has 15 copies of five products. Fireball is outside the [seven public sets](README.md#look-up-a-card-price-without-an-api-key), so the full total stays blank. A partial subtotal can still help you decide which cards to check.

## Try your own list

Save this as `binder.csv`. The two products share collector number MST001. Check the artwork and finish on the [Part the Mistveil checklist](https://api.pull-price.com/prices/fab-part-the-mistveil).

```csv
tcgplayer_id,quantity,printing
551458,2,Normal
543928,1,Cold Foil
```

Run `python3 sample_inventory.py binder.csv`. Use up to ten distinct TCGplayer product IDs. A blank printing accepts the headline finish. Quantities with the same product and finish are combined. The preview sends only public set requests. Your CSV, quantities and requested IDs stay local.

- Read `totalUsdCents` only when every copy was priced. Divide by 100 for USD. The subtotal includes only market prices up to seven UTC days old. Listings, older quotes and mismatches contribute nothing.
- Check `asOf`, `printing`, `card` and `source` in each matched row. A `printing_mismatch` means the headline finish differs from your request. Verify your copy before changing the CSV.
- An `outside_sample` row may exist in the full catalog. [Search for the printing](https://api.pull-price.com/find) or [preview both Nuu histories](https://api.pull-price.com/try?via=github&product=551458&compare=543928).

## Refresh the same CSV with the full API

[Get a free key](https://api.pull-price.com/signup?via=github) and set `PULLPRICE_KEY` in your local environment. Keep it out of the CSV and chat. One market refresh covers up to 100 product IDs. Run the first command to check history usage offline before choosing a plan.

```sh
python3 watchlist.py inventory.csv --check --days 90
python3 watchlist.py inventory.csv --inventory -o market.csv
```

Use a new output filename for each refresh. [Compare two exports](README.md#compare-two-inventory-exports-offline) or [estimate pricing for daily history](https://api.pull-price.com/pricing/estimate?products=5&days=90&refreshes=30#result). A key expands catalog access. Some products still have no current market price.
