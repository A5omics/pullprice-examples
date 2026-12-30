# One Piece DON!! card price history by TCGplayer ID

Two foil cards share the name **DON!! Card (Nami)**. Neither has a collector number. On December 30, 2026 the recorded daily average for PRB-02 was three times the EB-03 average. Check the release and artwork before choosing a card.

| Release | Card and product ID | Dec 28 | Dec 29 | Dec 30 |
| --- | --- | ---: | ---: | ---: |
| EB-03 | [Nami 677560](https://pull-price.com/cards/onepiece/EB-03/don-card-nami-677560) | $2.16 | $2.15 | $2.14 |
| PRB-02 | [Nami 655898](https://pull-price.com/cards/onepiece/PRB-02/don-card-nami-655898) | $6.45 | $6.42 | $6.42 |

[Compare the latest histories without a key](https://api.pull-price.com/try?via=github&product=677560&compare=655898) or [inspect the six recorded rows](snapshots/nami-don-2026-12-30.csv). The 30-day window ending December 30 contains just three observations per card. These are ungraded USD daily averages from TCGplayer through TCGCSV and may include listings. Leave the earlier days blank. They tell us nothing about completed sales.

## Search offline with Node.js 20 or newer

```sh
git clone --depth 1 https://github.com/A5omics/pullprice-examples.git
cd pullprice-examples
node one-piece-don.mjs Nami
node one-piece-don.mjs --compare 677560 655898
```

After cloning, both commands work without a key, dependencies or network access. The name search returns five candidates. Two carry the exact same title. Open the card links, then pass your chosen IDs in order. The comparison returns a history preview URL and a suggested inventory command. It makes no price request.

Search by set (`OP-01`), event (`"World Final"`) or exact product ID (`456059`). The [December 30 directory](one-piece-don-2026-12-30.json) covers 243 reviewed DON!! cards in 24 sets. The World Final promos 561656 and 619595 had no verified market quote in this sample. They have null previews and cannot be exported. For a numbered card use [the printed-number lookup](one-piece.md).

## Get JSON without installing anything

[Open the directory](https://api.pull-price.com/one-piece-don-cards) or [get all 243 entries as JSON](https://api.pull-price.com/one-piece-don-cards?format=json). This request returns product identities without prices.

```sh
curl -fsS 'https://api.pull-price.com/one-piece-don-cards?q=456059&format=json'
```

For an agent, keep the complete list of matches. Confirm the user's release and artwork before using `tcgplayerProductId`. Treat a null `historyPreview` as unavailable. Never substitute a similar name. The local Node module exports `findDon(query)`, `compareDon(ids)` and `donInventory(ids)`.

## Refresh selected prices and export history

This first command reads two public pages without a key. It checks the set, UUID, product ID, absent collector number and headline finish. It writes a new inventory file with one copy of each card. A mismatch stops the export.

```sh
node one-piece-don.mjs --inventory 677560 655898 --save nami.json
```

[Preview both cards and get a free key](https://api.pull-price.com/try?via=github&product=677560&compare=655898#selected-api). Set `PULLPRICE_KEY` privately in your environment. The following commands use API quota. The CSV export needs Python 3.10 or newer.

```sh
node inventory.mjs nami.json
python3 daily_history.py nami.json --days 30 --save nami-history.csv
```

Check each [market quote status](inventory.md) before using the subtotal. In the history CSV, join `card_id` to `cardId` in the inventory. Check `status` and `window_limited`. The requested window can exceed the available observations. Only use an average when `observed` is 1 and `observed_avg_usd` has a value.
