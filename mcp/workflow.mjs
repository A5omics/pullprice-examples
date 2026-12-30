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

const exactTitle = new RegExp(String.raw`^(?:_{5,6}|[Mm][Mm]:\\[Cc][Oo][Pp][Yy]|(?! )(?!.* $)(?=.*[\p{L}\p{N}])(?!\/\/)(?!.{0,2}\/\/.{0,2}$)(?!.*(?:[\p{C}]|:\/\/|[Ww]{3}\.|[Pp]{2}_(?:[Tt][Ee][Ss][Tt]|[Ll][Ii][Vv][Ee])_|\b[Bb][Ee][Aa][Rr][Ee][Rr]\s+[a-zA-Z0-9._~+\/-]{10,}|^[Bb][Ee][Aa][Rr][Ee][Rr]\s+[a-zA-Z0-9._~+\/-]+$|@(?![Ii][Gg][Nn][Ii][Ss][Tt][Ee][Rr]|[Gg][Ii][Cc]|[Rr]\b|[Tt][Ee][Ll]{2}1[Tt][Ee]|[Zz][Ee]|[Ss][Tt][Ee][Rr])|@[^ ]*\.))[\p{L}\p{N}\p{M} .,!?'"’():+#&/–*%$\[\]|…_=~@“”·\x60;{}—•-]+)$`, 'u')
function custom(args, exact) {
  const options = Object.fromEntries(['game','set','number','page','id','days','view'].map(k=>[k,{type:'string'}]))
  const {values:v, positionals, tokens} = parseArgs({args, options, allowPositionals:true, tokens:true})
  if (tokens.filter(t=>t.kind === 'option').length !== Object.keys(v).length ||
      positionals.length !== 1 || !positionals[0].trim() || !v.game ||
      Object.values(v).some(s=>!s.trim()) || (v.days && !v.id) || (v.view && !v.days))
    throw new Error('Invalid selection')
  const title=positionals[0].trim()
  if (exact && (title.length>300 || !exactTitle.test(title))) throw new Error('Invalid title')
  const query = exact ? {exact_name:title,game:v.game} : {q:title,game:v.game}
  // Keep literal stars out of the name field. Never drop one or guess a variant.
  if (!exact && query.q.includes('*')) {
    const parts = /^([^#*\r\n]+) #([A-Za-z0-9][A-Za-z0-9/*-]{1,49})$/.exec(query.q)
    if (!parts || v.number || !/\d/.test(parts[2]) || parts[2].split('*').length !== 2 ||
        parts[2].includes('//') || parts[1].trim() !== parts[1] || parts[1].length < 3)
      throw new Error('Invalid starred search')
    query.q = parts[1]
    query.collector_number = parts[2]
  }
  if (v.set) query.set = v.set
  if (v.number) {
    if (/pp_(live|test)_|bearer |:\/\/|www\.|\S\/\/\S/i.test(v.number)) throw new Error('Invalid collector number')
    query.collector_number = v.number
  }
  if (v.page) query.page = integer(v.page,20)
  return {query, confirmation:v.id, days:v.days, view:v.view ?? 'summary'}
}

export async function run(call, args) {
  const [name] = args
  if (name === 'watch') return watch(call, args.slice(1))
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
  const lookup = name === 'search' || name === 'exact'
  const {query,confirmation,days,view} = lookup ? custom(args.slice(1),name==='exact') :
    {query:cards.get(name),confirmation:args[1],days:args[2],view:args[3] ?? 'summary'}
  if (!query || (!lookup && (args.length > 4 || (args.length >= 2 && !confirmation))) ||
      !['summary','observations'].includes(view)) throw new Error('Invalid selection')
  if (days !== undefined) integer(days,90)
  const search = await call('searchCards', query)
  if (name==='exact' && search.data.some(c=>c.name.toLowerCase()!==query.exact_name.toLowerCase() ||
      c.game!==query.game || (query.set && c.set.code!==query.set) ||
      (query.collector_number && c.collectorNumber?.toLowerCase()!==query.collector_number.toLowerCase())))
    throw new Error('Unconfirmed printing')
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

// Pin both identifiers. Two different catalog cards may share a product ID.
async function watch(call, args) {
  const {values,positionals,tokens} = parseArgs({
    args,options:{days:{type:'string'},view:{type:'string'},'max-age-days':{type:'string'}},allowPositionals:true,tokens:true
  })
  const age = values['max-age-days'] ?? '7'
  if (!/^[0-7]$/.test(age)) throw new Error('Invalid selection')
  const days = values.days === undefined ? null : integer(values.days,90)
  const view = values.view ?? 'summary'
  if (tokens.filter(t=>t.kind==='option').length !== Object.keys(values).length ||
      (days && values['max-age-days'] !== undefined) || (!days && values.view !== undefined) ||
      !['summary','observations'].includes(view) ||
      !positionals.length || positionals.length > (days ? 50 : 100))
    throw new Error('Invalid selection')
  const pins = new Map()
  const finishes = new Map()
  for (const token of positionals) {
    const pair = /^([1-9]\d{0,8}):([a-f\d]{8}-(?:[a-f\d]{4}-){3}[a-f\d]{12})(?::f-([A-Za-z0-9_-]{2,342}))?$/i.exec(token)
    if (!pair || pins.has(Number(pair[1]))) throw new Error('Invalid selection')
    if (pair[3]) {
      // Reject noncanonical encodings, lossy UTF-8 and invisible finish labels.
      const finish=Buffer.from(pair[3],'base64url').toString('utf8')
      if (!finish || finish.trim()!==finish || /[\p{C}\p{Zl}\p{Zp}]/u.test(finish) ||
          Buffer.from(finish).toString('base64url')!==pair[3]) throw new Error('Invalid selection')
      finishes.set(Number(pair[1]),finish)
    }
    pins.set(Number(pair[1]),pair[2].toLowerCase())
  }
  if (finishes.size && finishes.size!==pins.size) throw new Error('Invalid selection')
  if (new Set(pins.values()).size !== pins.size) throw new Error('Invalid selection')
  const tcgplayer_ids = [...pins.keys()]
  const response = days
    ? await call('getBatchHistory',{tcgplayer_ids,days,view})
    : await call('getCurrentQuotes',{tcgplayer_ids,max_age_days:Number(age)})
  const {data,missing,...metadata} = response
  const rows = new Map(data.map(r=>[r.tcgplayerProductId,r]))
  const seen = [...rows.keys(),...missing]
  if (seen.length !== pins.size || rows.size !== data.length ||
      new Set(seen).size !== pins.size || seen.some(product=>!pins.has(product)))
    throw new Error('Unexpected response')
  const ordered = tcgplayer_ids.map(product=>{
    const pin = {tcgplayerProductId:product,id:pins.get(product)}
    const row = rows.get(product)
    if (!row || row.id !== pin.id) {
      return {...pin,status:row?'printing_mismatch':'missing',...(days?{[view]:null}:{price:null})}
    }
    if (finishes.has(product) && row.printing!==finishes.get(product)) {
      return {...pin,status:'finish_mismatch',expectedPrinting:finishes.get(product),
        ...(days?{[view]:null}:{price:null})}
    }
    if (days) {
      const count = view === 'summary' ? row.summary.observedCount : row.observations.length
      return {...row,status:count?'observed':'no_observations'}
    }
    return {...row,price:row.status==='quoted'?row.price:null}
  })
  if (days) return {...metadata,data:ordered}
  // One copy per confirmed product. Never turn an unavailable value into zero.
  const quoted = ordered.filter(row=>row.status==='quoted')
  let cents = 0
  for (const {price} of quoted) {
    const amount = Math.round(price * 100)
    if (metadata.currency !== 'USD' || !Number.isSafeInteger(amount) || amount <= 0 ||
        amount / 100 !== price || !Number.isSafeInteger(cents + amount))
      throw new Error('Unexpected response')
    cents += amount
  }
  const valuation = {
    requested:ordered.length, priced:quoted.length, excluded:ordered.length-quoted.length,
    coverage:!quoted.length?'unpriced':quoted.length===ordered.length?'complete':'partial',
    subtotalUsdCents:quoted.length ? cents : null
  }
  return {...metadata,valuation,data:ordered}
}
