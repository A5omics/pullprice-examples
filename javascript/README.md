# PullPrice for Node.js

Node 20.3+ on your server. [Get a key](https://api.pull-price.com/signup?via=gh-node) and set PULLPRICE_KEY in the server environment.

[Compare Python and Node.js price history](https://api.pull-price.com/clients) with two downloadable scripts that report the same fields for Charizard ex and Cloud.

```sh
npm install --ignore-scripts https://github.com/A5omics/pullprice-examples/releases/download/js-v1.1.0/pullprice-1.1.0.tgz
```

```js
import { pullprice } from 'pullprice'
const api = pullprice()
const ids = [517045, 630870]
console.log((await api.quotes(ids)).data)
console.log((await api.history(ids, {days: 7})).data)
```

Each method spends one API request. Use distinct positive numeric product IDs. Each quotes call accepts up to 100 IDs. TypeScript declarations are included. Match by product ID and printing. The full [response](https://api.pull-price.com/docs) includes data and can include missing IDs. Quotes request market prices up to seven UTC days old. A null price is unknown. History may include asking prices or carried data. Check the basis and date. On HTTP errors inspect status and retryAfter before retrying. Both methods accept an optional AbortSignal in the options object as signal.

## Choose a history window

| Plan | Products per history call | Maximum requested days |
| --- | ---: | ---: |
| Free | 2 | 30 |
| Hobby | 10 | 90 |
| Starter | 25 | 90 |
| Pro or Business | 50 | 90 |

The client defaults to 30 days. To compare a longer window, replace the final line above with the following code.

```js
const batch = await api.history(ids, {days: 90})
console.log('Window in days', batch.days)
for (const row of batch.data) {
  const observed = row.history.filter(p => p.observed && p.avg != null)
  console.log(row.tcgplayerProductId, row.printing, observed.length)
}
console.log('Unknown products', batch.missing)
```

Check `batch.days` before comparing windows. Free returns 30 for a 90-day request. The number of observed days can be lower, even with a paid key. A batch over your plan size returns HTTP 403. Split the list or [compare plans](https://api.pull-price.com/pricing). The client never splits or retries automatically. For older dates on Starter and above, use the [single-card endpoint](https://api.pull-price.com/docs#history).

## Recover from a burst limit

Save [retry.mjs](https://github.com/A5omics/pullprice-examples/blob/main/javascript/retry.mjs) beside your application. It is a separate example for the server-side SDK. Use it for a single read at a time.

```js
import { pullprice } from 'pullprice'
import { readWithBackoff } from './retry.mjs'

const api = pullprice()
const quotes = await readWithBackoff(signal => api.quotes([517045, 630870], { signal }))
console.log(quotes.data)
```

A burst HTTP 429 includes a delay in seconds in `Retry-After`. This example honors that minimum, waits at least one then two seconds and adds up to 499 ms of jitter. It permits two retries within a 90-second deadline. A delay over 60 seconds, an invalid hint or a missing hint stops the loop. Reduce concurrency if bursts recur.

A monthly quota HTTP 429 has no retry delay. Stop automated requests until the reset. The raw HTTP response includes `X-Quota-Reset`. SDK 1.1.0 exposes this header as `error.quotaReset` or null when absent. Check your [dashboard](https://api.pull-price.com/dashboard) for monthly usage. Do not wrap a whole workflow or add a second automatic retry layer.

From the repository root, run `node --test javascript/retry.test.mjs` to simulate both limits and cancellation without spending requests.
