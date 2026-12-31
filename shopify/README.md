# Display a card price in Shopify

Use a duplicate theme to preview the section. It reads one printing per product and leaves your selling price and checkout unchanged. Skip this section for products where different variants represent different printings.

1. Add a product metafield definition of type URL with namespace and key `custom.pullprice_card`.
2. On a matching product, paste the exact canonical card URL from [the catalog](https://pull-price.com/cards), without a trailing slash.
3. In the duplicate theme, create a section named `pullprice.liquid` in Sections and paste [the entire file](pullprice.liquid).
4. In the theme editor open the product template and add **PullPrice reference**. Confirm set, finish and date on desktop and mobile. Check an unconfigured product has no public frame. Publish only after verifying the preview.

For a single fixed card, use the HTML under **Embed this card** in a Custom Liquid block instead. The embedded frame contacts pull-price.com when viewed. It needs no store token. Remove the section to stop loading it.
