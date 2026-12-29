import {parseArgs} from 'node:util'

const cards = new Map([
  ['charizard', {q:'Charizard ex', game:'pokemon', set:'mew-23237', collector_number:'199/165'}],
  ['cloud', {q:'Cloud', game:'magic', set:'fin-24219', collector_number:'10'}],
  ['nuu', {q:'Nuu', game:'flesh-blood-tcg', set:'mst-23476', collector_number:'MST001'}]
])

function integer(value, max) {
  if (!/^[1-9]\d*$/.test(value) || Number(value) > max) throw new Error('Invalid selection')
  return Number(value)
}

function custom(args) {
  const options = Object.fromEntries(['game','set','number','page','id','days','view'].map(k=>[k,{type:'string'}]))
  const {values:v, positionals, tokens} = parseArgs({args, options, allowPositionals:true, tokens:true})
  if (tokens.filter(t=>t.kind === 'option').length !== Object.keys(v).length ||
      positionals.length !== 1 || !positionals[0].trim() || !v.game ||
      Object.values(v).some(s=>!s.trim()) || (v.days && !v.id) || (v.view && !v.days))
    throw new Error('Invalid selection')
  const query = {q:positionals[0].trim(), game:v.game}
  if (v.set) query.set = v.set
  if (v.number) query.collector_number = v.number
  if (v.page) query.page = integer(v.page,20)
  return {query, confirmation:v.id, days:v.days, view:v.view ?? 'summary'}
}

export async function run(call, args) {
  const [name] = args
  if (name === 'estimate') {
    if (args.length !== 4) throw new Error('Invalid selection')
    const input = {products:integer(args[1],1000000), refreshes:integer(args[2],744), days:integer(args[3],90)}
    const result = await call('estimateBatchHistory',input)
    const plan = result.plans.find(p=>p.id === result.recommended && p.fits)
    return {...input, plan:plan?.name ?? null, monthlyUSD:plan ? plan.priceCents / 100 : null,
      monthlyCalls:plan?.monthlyCalls ?? null, plans:result.plans.map(p=>({
        name:p.name, monthlyUSD:p.priceCents / 100, monthlyCalls:p.monthlyCalls,
        monthlyLimit:p.monthlyLimit, historyDays:p.historyDays, fits:p.fits
      }))}
  }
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
  const {query,confirmation,days,view} = name === 'search' ? custom(args.slice(1)) :
    {query:cards.get(name),confirmation:args[1],days:args[2],view:args[3] ?? 'summary'}
  if (!query || (name !== 'search' && (args.length > 4 || (args.length >= 2 && !confirmation))) ||
      (days !== undefined && !['30','90'].includes(days)) ||
      !['summary','observations'].includes(view)) throw new Error('Invalid selection')
  const search = await call('searchCards', query)
  if (!confirmation) return search
  const card = search.data.find(c => c.id === confirmation)
  if (!card?.tcgplayerProductId) throw new Error('Choose a listed card with a product ID')
  if (days) {
    const result = await call('getBatchHistory', {
      tcgplayer_ids:[card.tcgplayerProductId], days:Number(days), view
    })
    const {data, missing, ...window} = result
    const row = data.find(r => r.tcgplayerProductId === card.tcgplayerProductId)
    if (!row) return {card, ...window, status:'missing', history:null}
    if (row.id !== card.id || row.game !== card.game || row.setName !== card.set.name) {
      return {card, ...window, status:'printing_mismatch', history:null}
    }
    const count = view === 'summary' ? row.summary.observedCount : row.observations.length
    return {card, ...window, status:count ? 'observed' : 'no_observations', history:row}
  }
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
