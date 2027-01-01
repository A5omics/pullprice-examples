# A read-only trading card price block for WooCommerce

[Download the prototype plugin ZIP](https://raw.githubusercontent.com/A5omics/pullprice-examples/main/woocommerce/pullprice-reference.zip) · [Source](pullprice-reference/) · [SHA-256](SHA256SUMS)

Show a market reference alongside your own price on a simple product page. Each product uses one exact PullPrice card URL. The block leaves your selling price, inventory and checkout alone. It needs no API key.

## Try it on a staging store

1. In **Plugins → Add New Plugin → Upload Plugin**, install and activate the ZIP with WooCommerce active.
2. Find the exact printing in the [card catalog](https://pull-price.com/cards). Check the URL with the [widget builder](https://api.pull-price.com/widget). Use the card page URL itself, without a query, trailing slash or `/embed`.
3. Set the product custom field `pullprice_card_url` to this URL. If your store hides custom fields, use your existing product metadata tool or WP-CLI. The example below changes the field on the product ID you enter. Use a test product.
4. Add **PullPrice card reference** to a single-product template in the block editor. Alternatively place `<!-- wp:pullprice/reference /-->` in the product description using the code editor. Use one placement per page.
5. Open the published staging product. Expand **Compare the market price**. Check the name, finish, source and date, then repeat on a narrow screen. Leave the block off products with mismatched variants.

~~~sh
wp post meta update PRODUCT_ID pullprice_card_url 'https://pull-price.com/cards/flesh-blood-tcg/mst-23476/nuu-alluring-desire-mst001'
~~~

Variable products, drafts, missing links and malformed URLs render no reference. The plugin checks URL shape locally. A valid-looking URL can still point to a missing or incorrect card. Confirm each mapping before going live.

## Failure and privacy behavior

The shopper’s browser loads a public frame from pull-price.com. No store token is sent. The frame uses a no-referrer policy. Disclose this external request as appropriate for your store. Sites with a content security policy must permit the frame origin. A widget can display a price, an unavailable notice or a browser error. The surrounding block always provides a direct link and tells the shopper to use the listed store price if the reference is unavailable. Do not treat an empty price as zero.

To remove it, delete the block and deactivate the plugin. The custom field remains until you remove it. For a larger integration that needs server-side pricing, [estimate your request volume](https://api.pull-price.com/pricing/estimate).

## Prototype checks

On January 1, 2027, we tested the ZIP in WordPress Playground with WordPress 7.2, WooCommerce 11.4.2 and PHP 8.3.38. The product description rendered one Nuu Normal reference on a simple product page. Rendering left the test product’s price and stock unchanged. In a separate browser fixture using that block output, the fallback text and link remained visible when the frame failed to load and when it returned HTTP 503. Check your theme’s editor, page layout and purchase flow before deploying.
