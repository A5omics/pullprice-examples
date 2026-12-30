# Japanese Pokémon prices by pattern and collector number

Two Japanese **Pikachu 025/165** cards can both say Holofoil in a price feed. In Pokémon Card 151, the [Master Ball Pattern](https://pull-price.com/cards/pokemon-japan/sv2a-23599/pikachu-025-165-master-ball-pattern-025-165) is TCGplayer **566726**. The [Poké Ball Pattern](https://pull-price.com/cards/pokemon-japan/sv2a-23599/pikachu-025-165-poke-ball-pattern-025-165) is **566573**. Check the pattern on the card before assigning a price.

## Compare two price histories without a key

Choose a pair and select **Show prices**. Each link opens the Master Ball Pattern first. The last column identifies the second card.

| Japanese set | Card | Master Ball ID | Other printing |
| --- | --- | ---: | --- |
| SV2a · Pokémon Card 151 | [Pikachu 025/165](https://api.pull-price.com/try?via=github&product=566726&compare=566573) | 566726 | Poké Ball 566573 |
| SV8a · Terastal Fest ex | [Fan Rotom 131/187](https://api.pull-price.com/try?via=github&product=604599&compare=602547) | 604599 | Mirror Foil 602547 |
| SV11B · Black Bolt | [Snivy 001/086](https://api.pull-price.com/try?via=github&product=637092&compare=637164) | 637092 | Poké Ball 637164 |
| SV11W · White Flare | [Sewaddle 001/086](https://api.pull-price.com/try?via=github&product=637236&compare=637308) | 637236 | Poké Ball 637308 |

For [Fan Rotom](https://pull-price.com/cards/pokemon-japan/sv8a-23909/fan-rotom-master-ball-pattern-131-187), the third option is the [Normal printing](https://pull-price.com/cards/pokemon-japan/sv8a-23909/fan-rotom-131-187), **602546**. The same number can appear in different sets. Use the set code and title as well as the number.

## Find a printing in Python

Use Python 3.10 or newer. Save [japanese_patterns.py](japanese_patterns.py) and the [December 30, 2026 directory](japanese-patterns-2026-12-30.json) together, or run from this repository. These searches run offline with no packages or API key.

```sh
python3 japanese_patterns.py "Pikachu #025/165" --set sv2a
python3 japanese_patterns.py "Fan Rotom" --set sv8a
python3 japanese_patterns.py 001/086 --set sv11b
python3 japanese_patterns.py 001/086 --set sv11w
```

The directory contains 1,653 product identities across these four sets. It stores no prices. Keep leading zeros. If `truncated` is true, narrow the query to see all the candidates. Use the [full finder](https://api.pull-price.com/find?game=pokemon-japan) for other sets.

`pairs` lists possible comparisons after checking set, base title, number and finish. Confirm both IDs yourself. For example, the December 30 White Flare directory lists Bouffalant ex and a Herdier record at 075/086. The script shows both candidates and refuses to compare them. It also excludes two Master Ball entries with missing finish data.

```sh
python3 japanese_patterns.py --compare 604599 602547
```

Open `comparisonPreview` in a browser or use the same two IDs below.

## Align daily prices by date with the API

Save [pullprice.py](pullprice.py) beside the script. [Get a free PullPrice API key](https://api.pull-price.com/signup?via=github) and set `PULLPRICE_KEY` in your local environment. Keep the key out of URLs, code and chat.

```sh
python3 japanese_patterns.py --compare 604599 602547 --history
```

The script makes one batch history request before retries and checks both card UUIDs, names, game, product IDs and finishes. Missing or changed products stop the comparison. A confirmed card can have an empty history.

Each `history.rows` entry contains a UTC date and USD decimal strings in `productOrder`. A missing observation is `null`. Dates with no observed average for either card are omitted. Use `sharedDates` to see how many days support a same-day comparison. Avoid comparing the last value on one chart with an earlier value on the other. Daily averages can include listings. For current market prices use the [market quote example](README.md#refresh-trading-card-prices-in-one-python-request).
