# Test a collection tracker

## Start with one known pair

Run `node tracker.mjs 629110 633104` to compare Nami from One Piece with Stitch from Disney Lorcana. Resolve each local printing to an exact TCGplayer product ID first. A name alone can span several sets and languages.

- **Adding history to an existing tracker** — Map your local card ID to a product ID. Group the returned points by product ID and printing. Store the date, USD value and observation flag. Keep the current quote's basis and date separate from the chart.
- **Backfilling a new installation** — Fetch the allowed window once. For a daily job request recent days, upsert by product, printing and date, and check for gaps after downtime. Reload the full window if the headline printing changes.
- **Comparing feeds** — Show USD and EUR separately. Compare like printings with like printings. Keep condition-specific prices separate from the product-level quote. Never infer an individual sale or an intraday high from a daily price.

## Exercise eight games

```sh
node tracker.mjs 737877 739355 732601 739047 738819 733754 735421 739557
```

These examples returned a quote and history in a live check on December 27, 2026 UTC. Coverage changes daily.

| TCGplayer product ID | Game | Example |
|---:|---|---|
| 737877 | Digimon | MirageGaogamon |
| 739355 | Flesh and Blood | Graphene Chelicera |
| 732601 | Disney Lorcana | Beast, Snowfield Troublemaker |
| 739047 | Magic | Sol Ring |
| 738819 | One Piece | Nami |
| 733754 | Pokémon | Mewtwo |
| 735421 | Star Wars Unlimited | Cassian Andor |
| 739557 | Yu-Gi-Oh! | Field Center Token |

## Exercise empty states

```sh
node tracker.mjs 738631 530697 999999999
```

In the same check, 738631 returned `no_quote`, 530697 returned `reference_only`, and 999999999 returned `unknown_product`. The first two may gain live prices. Only use a valid current quote in totals, preserve the as-of date and tell users how many rows were excluded.

[Try your own IDs](https://api.pull-price.com/try?via=github) · [Check your plan](https://api.pull-price.com/pricing?via=github)
