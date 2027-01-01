# How fast is the PullPrice card price API?

If you already have TCGplayer product IDs, start with a [market quote](https://api.pull-price.com/docs#quotes). Use card search to resolve names once, then save the selected IDs. The two-card batch below retrieves full card records. A quote returns fewer fields.

## Regional measurements on January 1, 2027

All **768 authenticated requests** returned usable results across four US edge locations. The observed error rate was 0%. Median response times ranged from **40.8 to 48.7 ms on cache hits** and **51.8 to 135.8 ms on misses**.

Name search had the highest p95 on cache misses in three of the four locations. At LAX, the p95 for an uncached name search was 343.8 ms. A quote by product ID took 130.7 ms at the same percentile. For a portfolio refresh, saving the IDs lets you skip that search entirely.

| Edge | Request | Miss p50 / p95 ms | Hit p50 / p95 ms | Miss / hit calls | Median bytes, miss / hit | Errors |
|---|---|---:|---:|---:|---:|---:|
| DFW | Name search | 99.5 / 164.1 | 40.8 / 46.3 | 24 / 24 | 5,351 / 5,351 | 0 |
| DFW | Market quote | 91.5 / 110.3 | 41 / 49 | 24 / 24 | 390 / 390 | 0 |
| DFW | Two card records | 94.4 / 104.8 | 42.4 / 59.6 | 24 / 24 | 2,890 / 2,890 | 0 |
| DFW | 30-day history | 94.8 / 104.2 | 41.1 / 50.4 | 24 / 24 | 2,195 / 2,195 | 0 |
| IAD | Name search | 105.9 / 325.3 | 46.2 / 75 | 24 / 24 | 5,351 / 5,351 | 0 |
| IAD | Market quote | 51.8 / 79.8 | 44.4 / 48.7 | 24 / 24 | 390 / 390 | 0 |
| IAD | Two card records | 56.2 / 69.3 | 45.9 / 71 | 24 / 24 | 2,890 / 2,890 | 0 |
| IAD | 30-day history | 60 / 71.9 | 44.7 / 51.4 | 24 / 24 | 2,195 / 2,195 | 0 |
| LAX | Name search | 135.8 / 343.8 | 42.5 / 66.7 | 24 / 24 | 5,351 / 5,351 | 0 |
| LAX | Market quote | 124.2 / 130.7 | 42.2 / 64.1 | 24 / 24 | 390 / 390 | 0 |
| LAX | Two card records | 123.9 / 145.2 | 43.5 / 58 | 24 / 24 | 2,890 / 2,890 | 0 |
| LAX | 30-day history | 127.2 / 145.9 | 42.5 / 53.1 | 24 / 24 | 2,195 / 2,195 | 0 |
| MSP | Name search | 93.2 / 158.4 | 48.7 / 68.3 | 24 / 24 | 5,351 / 5,351 | 0 |
| MSP | Market quote | 86.8 / 106.7 | 46.4 / 64.8 | 24 / 24 | 390 / 390 | 0 |
| MSP | Two card records | 85.3 / 205.4 | 47.1 / 62.8 | 24 / 24 | 2,890 / 2,890 | 0 |
| MSP | 30-day history | 89.9 / 116.7 | 44.9 / 89.5 | 24 / 24 | 2,195 / 2,195 | 0 |

The [timing sample](snapshots/benchmark-2027-01-01.json) contains no keys, response bodies or customer traffic. Run this from the repository root with Node.js 22 or newer. It works offline.

```sh
node benchmark.mjs --report snapshots/benchmark-2027-01-01.json
```

## Test your own connection

[Get a Free key](https://api.pull-price.com/signup) and use the same `PULLPRICE_KEY` environment variable as the [client examples](https://api.pull-price.com/clients). If you set `PULLPRICE_API_KEY`, it takes precedence. Keep it on your server or development machine. These examples use the built-in Node.js HTTP client. You only need [benchmark.mjs](benchmark.mjs) for a live run.

```sh
node benchmark.mjs --quick
```

The quick run uses eight calls. It looks up one Magic card by name, gets a quote by product ID, reads two card records together and requests one 30-day history. Each request runs twice. Compare the two rows for each route if you see both cache states. Eight calls can help diagnose an integration, but give too few samples for a reliable p95.

| Option | Calls on completion | Pace | When to use |
|---|---:|---:|---|
| `--quick` | 8 | Up to 28/min | First check on Free |
| `--full` | 192 | Up to 28/min | Repeat the full sample on Free in about seven minutes |
| `--hobby` | 192 | Up to 96/min | Match the regional test pace on [Hobby or above](https://api.pull-price.com/pricing) |

Choose one mode. Check remaining quota and leave room for your other traffic. Hits count too. A rate limit, authentication rejection, network failure or server error stops the run. A partial file is saved for inspection. Run `node benchmark.mjs --report timings-123.json` with the actual filename printed by the script.

## Reading the numbers

- **Latency** runs from starting fetch through reading the body, before JSON parsing. The first connection is included. p50 is the median by nearest rank and p95 is the observation at rank ⌈0.95 × n⌉. At 24 observations the latter is the second slowest. Bytes measure the decoded body.
- **Cache state** comes from `X-Cache` on each response. A miss means the API response cache had no reusable entry. The database, connections and authentication cache may already be warm. A repeat can still miss. The location comes from the Cloudflare edge code in `CF-Ray`.
- **Workload** uses eight product IDs each from Magic, Pokémon and Flesh and Blood. Each product gets four requests in rotating order, repeated once each. Search must include the requested name among five results. A quote must have a positive market price. The two-card response must preserve both IDs in order. History needs a positive observed average for the requested ID.
- **Failures** include non-200 responses and connection failures. Unusable also includes successful HTTP responses that failed the content checks. Both stay in the request count. Only useful results enter latency and size percentiles. Card availability can change between runs.

Each standard GitHub runner used a separate Hobby test key. The runners used different operating system images, so differences by location can include client and network effects. These are synthetic client observations from the [measurement run](https://github.com/A5omics/pullprice-examples/actions/runs/53186292583). They do not predict a particular customer's latency or guarantee availability. Test from the network where your application runs.
