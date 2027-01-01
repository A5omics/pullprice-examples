# Embed two trading card prices without an API key

Save [index.html](index.html) and open it in a browser with internet access. These two Flesh and Blood products have the same name and number. The exact URL determines which printing loads. Both frames contact pull-price.com and show a source and date when a market price is available.

## Use your own cards

1. [Open the comparison](https://api.pull-price.com/try?via=github&product=551458&compare=543928), replace either ID and choose **Show prices**.
2. Under each chart, expand **Embed the price**. Check the live widget and copy the HTML. Without JavaScript, select the code in the text box. For a card without a chart, use the [widget builder](https://api.pull-price.com/widget).
3. Replace the matching iframe, heading and fallback link in the example. Give each frame a distinct title. Keep the fallback link visible even when the frame fails.
4. Confirm the printing, price date and mobile layout on your own HTTPS site. Keep your checkout price independent of this display.

If your site uses a content security policy, its frame sources must allow https://pull-price.com. When inline styles are disabled, the frame uses a 280-pixel width. For narrower containers, apply a max-width of 100% and a zero border in your stylesheet.

For hundreds of products, [estimate server-side batch costs](https://api.pull-price.com/widget#storefront) before placing many frames on one page. Keep API keys on the server.
