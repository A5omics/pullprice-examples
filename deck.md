# Price a Magic Foundations deck list

Use Python 3.10+ from the repository root. The importer downloads the [Foundations checklist](https://api.pull-price.com/prices/mtg-foundations.csv) once. Names and quantities stay on your computer. No key or paid API calls are needed.

```sh
python3 deck.py cats.txt
```

The [60-card example](cats.txt) leaves 24 Plains unspecified. With the January 1, 2027 checklist, **36/60** copies had a recent market price. The other 24 had four possible printings. The subtotal covers only the priced copies, in US cents.

Find the Plains row in `lines`. Compare the collector numbers, finishes, dates and card links in `choices`. If the card matches number 272, change the final line to `24 Plains #272` and run again. On that same checklist this brings coverage to **60/60**. Prices and availability can change.

## Import your list

Save one line per entry using a quantity and name, optionally followed by the exact collector number. For example, `4x Ajani's Pridemate #135`. Use at most 250 lines. Remove headings and sideboard labels. This example assumes the Foundations set and the finish shown in the checklist. Confirm the finish before using the subtotal.

The importer compares names without regard to case and includes variants with parenthetical suffixes. It leaves ambiguous, unmatched, stale, missing and non-market prices out of the subtotal. If nothing qualifies, the subtotal is null. Run `python3 -B -m unittest test_deck` to check these cases offline.

For other sets, [identify the printing](compare-printings.md) and [request a free key](https://api.pull-price.com/signup?via=gh-deck) for repeated product ID lookups and history.
