# Build a two-card price chart in Node.js

Use Node 20+ and the files in this repository. Try two versions of Nuu, Alluring Desire from Flesh and Blood. The December 30, 2026 sample runs offline without a key or packages.

~~~sh
git clone --depth 1 https://github.com/A5omics/pullprice-examples.git
cd pullprice-examples
node chart.mjs --sample
~~~

Open the printed index.html path in a browser. Each run creates a private directory in the working folder. Delete it when finished. The chart sends no analytics. The optional free-key link identifies the tutorial to PullPrice when you open it.

## 1. Resolve the product

Compare Normal (551458) with Marvel Cold Foil (543928). A name alone would mix two products. The product function in [chart.mjs](chart.mjs) reads a number from a clean TCGplayer product URL locally. It never visits the supplied address. Remove query strings first. Check the returned name and printing before using a price. If you have a PullPrice URL, [resolve the card page](card-link.md) first.

## 2. Refresh only on demand

Set PULLPRICE_KEY in your terminal environment through a secret manager. Keep it out of URLs, source files and HTML.

~~~sh
node chart.mjs https://www.tcgplayer.com/product/551458 543928
~~~

Open the file before answering the prompt. Type y once to refresh. Compare the new file with the first. Press Enter to exit. Each fetch uses one history request for up to two products over 30 days, before retries. Even an unchanged response counts against quota.

[tracker.mjs](tracker.mjs) keeps an ETag and validated data in memory for this process. Reusing the same tracker and ordered IDs lets the server return 304 when the data is unchanged. A new process starts cold. In a shared app keep a separate tracker per key. Run the cache tests with `node --test tracker.test.mjs`.

## 3. Read the graph

Expand Daily averages and compare the dollar ranges before comparing slopes. Each panel scales independently. The chart draws a segment only between adjacent UTC days with observed positive averages. Carried prices and missing observations leave gaps. The latest daily average can differ from a current market quote.

Run `node --test chart.test.mjs` to check gaps, flat series and unknown products. To track larger lists, [estimate the requests for your collection](https://api.pull-price.com/pricing/estimate).

[Compare the monthly cost of running a feed and using an API](cost.md) for a 1,000-product history dashboard.
