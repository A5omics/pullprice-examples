# Compare two trading cards with Node.js

Check market prices and daily history for two exact printings. A name can hide different artwork, rarity or finish. Even a collector number can match two cards, as the Nuu example shows.

To see the charts without a key, pick a pair below and open its preview. Choose **Show prices** to check both cards. The Free and Hobby signup forms keep the two IDs for your first request.

For the command line, use Node.js 22.12 or newer from the repository root. The [standalone command](skills/pullprice/scripts/pullprice.mjs) needs no packages. [Get a free key](https://api.pull-price.com/signup?via=github) and configure PULLPRICE_KEY in your local environment. Keep the key out of chat and command arguments.

Choose a pair below. The first command requests both USD quotes in one call. The second requests both 30-day summaries in another. The numbers in the table are **days with an observed average** from a December 29, 2026 test. Run the commands for the latest data. A window can end yesterday while a set updates.

| Game | Set | First card | Second card |
| --- | --- | ---: | ---: |
| Magic | [MTG Final Fantasy](#pair-1) | 29/30 | 24/30 |
| Magic | [MTG Foundations](#pair-2) | 30/30 | 7/30 |
| Pokémon | [Pokémon 151](#pair-3) | 30/30 | 29/30 |
| Pokémon | [Pokémon Scarlet & Violet Base Set](#pair-4) | 25/30 | 30/30 |
| Flesh and Blood | [Part the Mistveil](#pair-5) | 4/30 | 7/30 |
| Flesh and Blood | [Welcome to Rathe](#pair-6) | 11/30 | 15/30 |

## Read the results

Each argument joins the TCGplayer product ID and PullPrice card UUID. Keep both together. A matching UUID confirms the catalog card. Compare the returned printing to your copy before using its price, especially for foil cards.

Use price only when status is quoted. Report the asOf date. A missing or mismatched printing has no usable price. For history, compare first and last observation dates alongside their averages. The averages may include listings. Four observed days out of 30 means the summary found four stored averages. Never fill the remaining days with zeros or infer a daily trend.

### Why can a current quote have zero observed days?

PullPrice records the first raw reading each month and writes another when the price or low changes. The API can carry the last stored value forward with `observed: false`. The skill excludes those repeated points. A zero count alone tells you neither whether the feed ran nor whether a card is worthless.

For example, [Blessing of Focus (Blue)](https://pull-price.com/cards/flesh-blood-tcg/dyn-17678/blessing-of-focus-blue-dyn161) had a $0.21 quote dated December 29, 2026. The last stored price was also $0.21 on December 8. The seven-day summary ending December 29 therefore showed zero observed days. Check the quote date for freshness. To find earlier observations, try a longer history window within your plan.

[Check the cost of tracking more cards](https://api.pull-price.com/pricing/estimate) or [search for another printing](https://api.pull-price.com/agents#skill).

<a id="pair-1"></a>

## Magic · MTG Final Fantasy

- [Cloud, Midgar Mercenary #10](https://pull-price.com/cards/magic/fin-24219/cloud-midgar-mercenary-10) · Normal
- [Cloud, Midgar Mercenary (Borderless) #375](https://pull-price.com/cards/magic/fin-24219/cloud-midgar-mercenary-borderless-375) · Normal

[Preview both price histories](https://api.pull-price.com/try?via=github&product=630870&compare=630878) · [Explore the set](https://api.pull-price.com/prices/mtg-final-fantasy)

```sh
node skills/pullprice/scripts/pullprice.mjs watch 630870:f1792dcd-0445-4e31-b0f5-6e302cc4afe9 630878:2888977b-1e7a-46c8-93c5-2abf6f82994d
node skills/pullprice/scripts/pullprice.mjs watch 630870:f1792dcd-0445-4e31-b0f5-6e302cc4afe9 630878:2888977b-1e7a-46c8-93c5-2abf6f82994d --days 30
```

<a id="pair-2"></a>

## Magic · MTG Foundations

- [Llanowar Elves #227](https://pull-price.com/cards/magic/fdn-23556/llanowar-elves-227) · Normal
- [Llanowar Elves (Showcase) (Fracture Foil) #439](https://pull-price.com/cards/magic/fdn-23556/llanowar-elves-showcase-fracture-foil-439) · Foil

[Preview both price histories](https://api.pull-price.com/try?via=github&product=557921&compare=591814) · [Explore the set](https://api.pull-price.com/prices/mtg-foundations)

```sh
node skills/pullprice/scripts/pullprice.mjs watch 557921:dd0e9484-7b46-490c-b72c-fe16b920c21c 591814:83cd7a0e-77e1-4490-b98c-4ef41925d5fa
node skills/pullprice/scripts/pullprice.mjs watch 557921:dd0e9484-7b46-490c-b72c-fe16b920c21c 591814:83cd7a0e-77e1-4490-b98c-4ef41925d5fa --days 30
```

<a id="pair-3"></a>

## Pokémon · Pokémon 151

- [Charizard ex - 006/165](https://pull-price.com/cards/pokemon/mew-23237/charizard-ex-006-165-006-165) · Holofoil
- [Charizard ex - 199/165](https://pull-price.com/cards/pokemon/mew-23237/charizard-ex-199-165-199-165) · Holofoil

[Preview both price histories](https://api.pull-price.com/try?via=github&product=502558&compare=517045) · [Explore the set](https://api.pull-price.com/prices/pokemon-151)

```sh
node skills/pullprice/scripts/pullprice.mjs watch 502558:01046fa4-05de-45b7-8b04-b070bca835a8 517045:b1b6bda2-caae-44bb-82c8-36b77d75905f
node skills/pullprice/scripts/pullprice.mjs watch 502558:01046fa4-05de-45b7-8b04-b070bca835a8 517045:b1b6bda2-caae-44bb-82c8-36b77d75905f --days 30
```

<a id="pair-4"></a>

## Pokémon · Pokémon Scarlet & Violet Base Set

- [Gardevoir ex - 086/198](https://pull-price.com/cards/pokemon/svi-22873/gardevoir-ex-086-198-086-198) · Holofoil
- [Gardevoir ex - 245/198](https://pull-price.com/cards/pokemon/svi-22873/gardevoir-ex-245-198-245-198) · Holofoil

[Preview both price histories](https://api.pull-price.com/try?via=github&product=487951&compare=486623) · [Explore the set](https://api.pull-price.com/prices/pokemon-scarlet-violet)

```sh
node skills/pullprice/scripts/pullprice.mjs watch 487951:3e49c7cb-f52f-4733-8122-0e83656f5743 486623:f2f88ffc-21da-42a4-9ea0-93d5e9a46f6c
node skills/pullprice/scripts/pullprice.mjs watch 487951:3e49c7cb-f52f-4733-8122-0e83656f5743 486623:f2f88ffc-21da-42a4-9ea0-93d5e9a46f6c --days 30
```

<a id="pair-5"></a>

## Flesh and Blood · Part the Mistveil

- [Nuu, Alluring Desire #MST001](https://pull-price.com/cards/flesh-blood-tcg/mst-23476/nuu-alluring-desire-mst001) · Normal
- [Nuu, Alluring Desire (Marvel) #MST001](https://pull-price.com/cards/flesh-blood-tcg/mst-23476/nuu-alluring-desire-marvel-mst001) · Cold Foil

[Preview both price histories](https://api.pull-price.com/try?via=github&product=551458&compare=543928) · [Explore the set](https://api.pull-price.com/prices/fab-part-the-mistveil)

```sh
node skills/pullprice/scripts/pullprice.mjs watch 551458:68c81f5d-d6ae-465b-930a-6d7f7bc9baf2 543928:0c55c913-ca8e-4f1a-a552-fc1a89059cb0
node skills/pullprice/scripts/pullprice.mjs watch 551458:68c81f5d-d6ae-465b-930a-6d7f7bc9baf2 543928:0c55c913-ca8e-4f1a-a552-fc1a89059cb0 --days 30
```

<a id="pair-6"></a>

## Flesh and Blood · Welcome to Rathe

- [Heart of Fyendal #WTR000](https://pull-price.com/cards/flesh-blood-tcg/wtr-2726/heart-of-fyendal-wtr000) · Unlimited Edition Rainbow Foil
- [Fyendal's Spring Tunic #WTR150](https://pull-price.com/cards/flesh-blood-tcg/wtr-2726/fyendal-s-spring-tunic-wtr150) · Unlimited Edition Rainbow Foil

[Preview both price histories](https://api.pull-price.com/try?via=github&product=225013&compare=225211) · [Explore the set](https://api.pull-price.com/prices/fab-welcome-to-rathe)

```sh
node skills/pullprice/scripts/pullprice.mjs watch 225013:37b271d7-cdfa-4da1-9f78-57de9195308c 225211:32dec2cd-db41-4f0c-81d4-d137070e1782
node skills/pullprice/scripts/pullprice.mjs watch 225013:37b271d7-cdfa-4da1-9f78-57de9195308c 225211:32dec2cd-db41-4f0c-81d4-d137070e1782 --days 30
```
