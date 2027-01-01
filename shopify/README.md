# Show a trading card price on a Shopify product

Show a dated PullPrice market reference beside your own price. The [Liquid section](pullprice.liquid) leaves inventory, checkout and selling prices unchanged. It uses one card URL per product and needs no token. The frame contacts pull-price.com when loaded.

## Preview on a duplicate theme

1. Find the exact printing in the [catalog](https://pull-price.com/cards). Paste its URL into the [widget preview](https://api.pull-price.com/widget). Check the game, set, printed number, finish and date.
2. Add a product metafield definition of type URL named `custom.pullprice_card`. Save the full card URL on the matching product. Omit query parameters, fragments, trailing slashes and `/embed`.
3. In the duplicate theme, create `sections/pullprice.liquid` and paste the [entire file](pullprice.liquid). Open a product template in the theme editor and add **PullPrice reference**.
4. Preview the product on a narrow screen and desktop. Check your selling price remains unchanged. Try the card link below the frame. A syntactically valid URL can still refer to a missing or incorrect card. Clear the metafield if the mapping fails.
5. Preview a product with no card URL. Shoppers should see no frame or link. Setup hints appear only in the editor.

## Products with variants

The section hides the reference on products with options by default. This also applies when replacing a previous copy of the section. If **every variant** is the same printing, you can add a product true/false metafield named `custom.pullprice_same_printing` and set it to true for that product. Leave it unset for mixed editions, languages or finishes. Recheck before adding new variants. The reference does not adjust for condition.

## Availability and removal

A missing or blocked frame leaves a direct card link. A broken card URL can affect both. Compare the printing against your product before publishing. Remove the section to stop loading frames. Updating this repository does not update copies installed in themes.

Local checks with Liquid 5.14.1 and Chrome at 320 and 1280 pixels used simulated product data and live frames. Shopify theme editor and development store verification remain pending.

For a server-side inventory review, [estimate API calls by catalog size](https://api.pull-price.com/widget#storefront) or [get a free key](https://api.pull-price.com/signup?via=storefront). Keep keys out of Liquid and customer browsers.
