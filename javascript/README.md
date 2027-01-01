# PullPrice for Node.js

Node 20.3+ on your server. [Get a key](https://api.pull-price.com/signup?via=gh-node) and set PULLPRICE_KEY in the server environment.

[Compare Python and Node.js price history](https://api.pull-price.com/clients) with two downloadable scripts that report the same fields for Charizard ex and Cloud.

```sh
npm install https://github.com/A5omics/pullprice-examples/releases/download/js-v1.0.0/pullprice-1.0.0.tgz
```

```js
import { pullprice } from 'pullprice'
const api = pullprice()
const ids = [517045, 630870]
console.log((await api.quotes(ids)).data)
console.log((await api.history(ids, {days: 7})).data)
```

Each method spends one API request. Pass 1–10 unique numeric product IDs. Match by product ID and printing. The full [response](https://api.pull-price.com/docs) includes data and can include missing IDs. Quotes request market prices up to seven UTC days old. A null price is unknown. History may include asking prices or carried data. Check the basis and date. On HTTP errors inspect status and retryAfter before retrying. Both methods accept an optional AbortSignal in the options object as signal.

## Recover from a burst limit

Save [retry.mjs](retry.mjs) beside your application. It is a separate example for the server-side SDK. Use it for a single read at a time.

```js
import { pullprice } from 'pullprice'
import { readWithBackoff } from './retry.mjs'

const api = pullprice()
const quotes = await readWithBackoff(signal => api.quotes([517045, 630870], { signal }))
console.log(quotes.data)
```

A burst HTTP 429 includes a delay in seconds in `Retry-After`. This example honors that minimum, waits at least one then two seconds and adds up to 499 ms of jitter. It permits two retries within a 90-second deadline. A delay over 60 seconds, an invalid hint or a missing hint stops the loop. Reduce concurrency if bursts recur.

A monthly quota HTTP 429 has no retry delay. Stop automated requests until the reset. The raw HTTP response includes `X-Quota-Reset`. SDK 1.0.0 exposes only the status and retry delay on HTTP errors, so check your [dashboard](https://api.pull-price.com/dashboard) for monthly usage. Do not wrap a whole workflow or add a second automatic retry layer.

From the repository root, run `node --test javascript/retry.test.mjs` to simulate both limits and cancellation without spending requests.
