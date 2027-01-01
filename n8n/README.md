# Get a Pokémon market price in n8n

Run one manual lookup for Charizard ex, Pokémon 151, 199/165 Holofoil. The [workflow JSON](pullprice.json) reads the [public set checklist](https://api.pull-price.com/prices/pokemon-151.csv). It needs no credentials and has no schedule or write step.

## Import and check the result

1. [Download the JSON](https://raw.githubusercontent.com/A5omics/pullprice-examples/main/n8n/pullprice.json) and save it as `pullprice.json`. In a blank n8n workflow, choose **Import from File** and select it.
2. Review the five nodes. The HTTP Request sends one GET to `api.pull-price.com`. It downloads CSV as a file and leaves authentication off.
3. Choose **Execute workflow**. Open **Keep recent USD market prices** and inspect the kept row. Check the product ID, printing, `price_usd`, `basis` and `as_of` together.

Tested with n8n 2.50.24. On January 1, 2027 UTC, product 517045 returned **$302.36** with basis `market` and date `2027-01-01`. The price and date can change. The source is TCGplayer via TCGCSV. The checklist quantity is a sample value.

If the last node keeps nothing, leave your stored price unchanged. Check **Match product and finish** first. No match means the ID or printing differs or the product is absent from this set. The final filter skips asking prices, blank or nonpositive amounts, invalid dates, future dates and observations older than seven UTC days. Inspect failed downloads separately. An empty result never means zero dollars.

## Try another card

Choose another row in **Read checklist rows**, then change both the ID and the exact printing in **Match product and finish**. Keep the ID as text. To change sets, use the corresponding CSV URL from a [supported checklist](https://api.pull-price.com/prices/pokemon-151) and update the product and finish for the new row.

## Move to a private catalog integration

For up to 100 product IDs across sets, [create a key](https://api.pull-price.com/signup?via=gh-n8n) and use the [JSON quotes endpoint](https://api.pull-price.com/docs#quotes) in a separate HTTP Request node. This is a different response format. Skip the CSV extractor.

- Set the method to GET and disable redirects. Use the URL below.
- Under Generic Credential Type, save a Header Auth credential named `Authorization` with the value `Bearer YOUR_KEY`. Keep the real value in the credential store. Never put it in a URL, workflow field, screenshot or export.
- Request JSON and split out `data`. Inspect `missing` on the original response as well. Require the intended product and printing, `status` equal to `quoted`, a positive `price` and its `asOf` date before changing a record. Each run consumes one API request.

```text
https://api.pull-price.com/v1/quotes?tcgplayer_ids=517045&market_only=true&max_age_days=7
```
