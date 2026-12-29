const cards = new Map([
  ['charizard', {q:'Charizard ex', game:'pokemon', set:'mew-23237', collector_number:'199/165'}],
  ['cloud', {q:'Cloud', game:'magic', set:'fin-24219', collector_number:'10'}],
  ['nuu', {q:'Nuu', game:'flesh-blood-tcg', set:'mst-23476', collector_number:'MST001'}]
])

export async function run(call, args) {
  const [name, confirmation] = args
  if (!args.length) {
    const estimates = []
    for (const [products, days] of [[2,30],[10,90]]) {
      const result = await call('estimateBatchHistory', {products, days, refreshes:30})
      const plan = result.plans.find(p => p.id === result.recommended && p.fits)
      if (!plan) throw new Error('No matching plan')
      estimates.push({products, days, refreshes:30, plan:plan.name,
        monthlyUSD:plan.priceCents / 100, monthlyCalls:plan.monthlyCalls})
    }
    return estimates
  }
  if (!cards.has(name) || args.length > 2) throw new Error('Invalid selection')
  const search = await call('searchCards', cards.get(name))
  if (!confirmation) return search
  const card = search.data.find(c => c.id === confirmation)
  if (!card?.tcgplayerProductId) throw new Error('Choose a listed card with a product ID')
  const result = await call('getCurrentQuotes', {
    tcgplayer_ids:[card.tcgplayerProductId], max_age_days:7
  })
  const row = result.data.find(r => r.tcgplayerProductId === card.tcgplayerProductId)
  if (!row) return {card, status:'missing', price:null}
  if (row.id !== card.id || row.game !== card.game || row.setCode !== card.set.code ||
      row.collectorNumber !== card.collectorNumber) {
    return {card, status:'printing_mismatch', price:null}
  }
  if (row.status !== 'quoted') return {card, status:row.status, price:null}
  return {card, currency:result.currency, source:result.source, quote:row}
}
