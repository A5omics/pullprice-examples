# PullPrice for Node.js

Node 20.3+ on your server. [Get a key](https://api.pull-price.com/signup?via=gh-node) and set PULLPRICE_KEY in the server environment.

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
