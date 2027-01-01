# Should you maintain a price feed or use an API?

For a daily snapshot of 500 products, [this quote example](inventory-500.md) fits Free. The more expensive job is rebuilding rolling history for every product. Decide which job you need before pricing it.

## Workload for a history dashboard

Suppose you display 90 days of daily raw prices for 1,000 distinct products and replace the full window nightly to pick up corrections. Use [tracker.mjs](tracker.mjs) with a 90-day request. On Hobby, ten products fit in a history batch. One plan check plus 100 batches per night costs 3,131 calls in a 31-day month. Allowing 10% for retries gives 3,445 calls against 30,000. A conditional 304 still counts. Pace requests under the minute limit and serve charts from your own cache.

Free covers a shorter 30-day window and two products per batch. Even for that shorter window, 501 calls per night would use 15,531 requests against 10,000. If you only need current prices, revisit the quotes path instead. Check [current limits and pricing](https://api.pull-price.com/pricing) and [estimate your own workload](https://api.pull-price.com/pricing/estimate).

## Example monthly cost in USD

These are planning assumptions as of January 1, 2027. Substitute your own measured hours. Assume both options cover the same printings and you already have permission to use a complete historical source at no extra charge. Exclude taxes and the frontend shared by both options. Value engineering time at $50/hour and spread initial work over 12 months.

| Cost | Maintain your feed | Use Hobby |
| --- | ---: | ---: |
| Initial import and mapping, 12 vs 3 hours divided over 12 months | $50.00 | $12.50 |
| Monthly refresh jobs, retries and alerts, 1 vs 0.5 hours | $50.00 | $25.00 |
| Monthly corrections and remapping, 1 vs 0.5 hours | $50.00 | $25.00 |
| Monthly customer support, 0.5 hours each | $25.00 | $25.00 |
| Monthly compute and storage | $5.00 | $3.00 |
| Monthly subscription | $0.00 | $7.99 |
| **Monthly equivalent in year one** | **$180.00** | **$98.49** |
| **After setup is paid off** | **$130.00** | **$85.99** |

Use (setup hours / months + recurring hours) × hourly cost + infrastructure + subscription + any source fees. With setup sunk, the API adds $5.99 in fixed costs here. It needs to save just over seven minutes a month at $50/hour to break even. If your existing feed takes the same time to maintain, keeping it saves $5.99 a month.

## Check the assumptions before switching

Run both paths on the same week of traffic. Count missing printings, late updates, changed historical values and minutes spent fixing issues. Compare exact finishes and retain the source date. Keep partial results out of cache until validated. Both paths still need monitoring and someone to explain discrepancies.

Self-hosting can also make sense if you need an unsupported source, a custom correction policy or longer retention than the plan provides. Check source rights and coverage first. A cheaper feed that omits your most important products fails that comparison.
