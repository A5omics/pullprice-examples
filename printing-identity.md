# Check a card’s printing before updating a collection

Akroma, Angel of Wrath and Ambush Commander both have collector number `001/062` in Magic’s The List Reprints. Matching on set and number alone can replace one with the other. Keep the number as text and save the selected product ID, game, PullPrice UUID, name and finish. Check them again before accepting a new headline quote.

## Try a wrong finish offline

With Python 3.10 or newer, run these commands from the repository root.

```sh
python3 check_identity.py
python3 -m unittest test_check_identity
```

The example deliberately changes one finish. The result `{11954: ['printing']}` means the product needs review. The [47 saved identities](identity-2027-01-01.json) contain no prices. To compare them with live headline quotes, set `PULLPRICE_KEY` in your local environment and run the following command. [Get a free key](https://api.pull-price.com/signup?via=github) if needed.

```sh
python3 check_identity.py --live
```

The script requests all 47 in one batch before retries. It exits with a nonzero status for changed or missing identities. A headline can change legitimately. Review each flagged row before updating your selection. A matching identity can still have a null price. Use only the eligible `price` field for market totals. For a specific finish, use [single-card history](https://api.pull-price.com/docs#history) with the exact printing label.

## Examples that expose a bad match

| Game | What can collide | What to check |
| --- | --- | --- |
| Magic | Brothers Yamazaki, products 11954 and 91248 | Preserve the suffixes in 160a and 160b. |
| Magic | Fable of the Mirror-Breaker, 262222, 262227 and 262225 | Select regular 141, showcase 357 or extended art 465. |
| Magic | Foundations Plains 589305 | The name contains 0272. The source number is 272. Preserve the source string, including zeroes when present. |
| Pokémon | Black Bolt Snivy 642450 and 636355 | Both read 001/086. The first is English and the second is Japanese. Only the first returned Reverse Holofoil history in this check. |
| Flesh and Blood | Surging Strike 225152, 225153 and 225154 | Red, yellow and blue pitch use separate IDs. For each, keep the edition and finish together. |
| Flesh and Blood | Figment of Erudition 502726 and 502728 | Both read DTD005. The Majestic product has Normal, the Marvel product has Cold Foil. |

## January 1, 2027 check

We compared a deliberate sample with TCGCSV product and price records, then queried the production API. We manually checked the collector numbers and variant names above. The script independently compares the saved identities to the live headline. Counts below describe this sample only.

| Game | Products | Identity mismatches | Valid explicit histories returned | Invalid finishes rejected |
| --- | ---: | ---: | ---: | ---: |
| Magic | 12 | 0 | 3 | 1 |
| Pokémon, English and Japanese | 20 | 0 | 3 | 3 |
| Flesh and Blood | 15 | 0 | 6 | 4 |

The Pokémon checks included Master Ball, Poké Ball and Mirror Foil products. Seven-day batch history matched all 20 IDs. Three Japanese base products rejected an English Reverse Holofoil selection. Magic and Flesh and Blood rarity and finish sets matched the source for all 27 products. Flesh and Blood pitch was read from the color in the product title. We also checked first and unlimited editions, rainbow foil and cold foil. No conflict required quarantine. This sample tests product identity and finish availability. It cannot establish the accuracy of every price or every printing.

See [Japanese patterns](japanese-patterns.md), [Flesh and Blood pairs](fab_marvel.py) and [the quote coverage report](quote-coverage.md).
