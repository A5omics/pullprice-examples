# Trading card prices and history with curl

Run these examples in Bash or Zsh on macOS or Linux. The first command uses a public CSV. The two JSON requests use the same product IDs so you can compare a current market quote with recorded daily averages.

## 1. Find a Pokémon card without a key

This filters the [Pokémon 151 checklist](https://api.pull-price.com/prices/pokemon-151) locally for one TCGplayer product ID. It requires curl and grep.

```bash
curl -q -fsS --max-time 20 'https://api.pull-price.com/prices/pokemon-151.csv' | grep '^517045,'
```

The line should start with `517045,`. Check that the name is Charizard ex, the printed number is 199/165 and the finish is Holofoil. Later columns give the USD price, basis, observation date and card link. A blank price means unavailable. If the filter returns nothing, [check the product](https://api.pull-price.com/find) before pricing it.

## 2. Compare two current market quotes

[Preview Charizard ex and Cloud](https://api.pull-price.com/try?via=github&product=517045&compare=630870) and select **Show prices** to check both printings. You can [get a free key](https://api.pull-price.com/signup?via=github) for the JSON requests below.

Run each block separately in an interactive terminal with shell tracing off. Paste the key when prompted and press Return. Input stays hidden. Each block sends the authorization header through standard input and makes one request.

```bash
(
  printf 'PullPrice API key: ' >&2
  IFS= read -rs pullprice_input || exit 1
  printf '\n' >&2
  printf 'Authorization: Bearer %s\n' "$pullprice_input" | \
    curl -q -sS --max-time 20 -f -H @- 'https://api.pull-price.com/v1/quotes?tcgplayer_ids=517045,630870&market_only=true&max_age_days=7'
)
```

Match each row in `data` by `tcgplayerProductId`. Check `printing`, `status` and `asOf`. Only use `price` when status is `quoted`. This request accepts USD market quotes up to seven UTC days old. Keep missing values blank. For examples of exclusions, see [set coverage](set-coverage.md).

## 3. Fetch up to 30 days of recorded averages


```bash
(
  printf 'PullPrice API key: ' >&2
  IFS= read -rs pullprice_input || exit 1
  printf '\n' >&2
  printf 'Authorization: Bearer %s\n' "$pullprice_input" | \
    curl -q -sS --max-time 20 -f -H @- 'https://api.pull-price.com/v1/history?tcgplayer_ids=517045,630870&days=30&observed_only=true'
)
```

In a January 1, 2027 test on Free, both products returned a market quote and 29 recorded dates each in the 30-day window. Counts and prices change.

Each matching product has a `history` array. Plot `avg` by `date` and leave gaps where there was no observation. These daily averages can include listings. They can differ from the current market quote. Check `missing` for unresolved IDs. Free supports both products in a single history request.

For another card, use the [printing finder](https://api.pull-price.com/find). Replace only the two numbers after `tcgplayer_ids=` and keep the URL quoted. For a failed request, [check the HTTP status](https://api.pull-price.com/docs/errors) before retrying. Never share headers or your API key.
