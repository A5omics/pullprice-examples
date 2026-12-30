// Node 20+ server-side only. Run node tracker.mjs 629110 633104
// Load PULLPRICE_KEY from your environment or a secret manager.
import { pathToFileURL } from 'node:url'

export async function loadCards(products, days = 30, key = process.env.PULLPRICE_KEY) {
  return createTracker(key)(products, days)
}

// One instance per key. Reuse it for periodic refreshes on the same server.
// Conditional requests still use quota. No key or result is written to disk.
export function createTracker(key = process.env.PULLPRICE_KEY) {
  if (!key) throw Error('Set PULLPRICE_KEY on your server.')
  const recent = new Map()
  const pending = new Map()
  return async (products, days = 30) => {
    const ids = normalize(products, days)
    const request = days + ':' + ids.join(',')
    const active = pending.get(request)
    if (active) return structuredClone(await active)
    const task = refresh(ids, days, key, recent)
    pending.set(request, task)
    try {
      return await task
    } finally {
      pending.delete(request)
    }
  }
}

// Reject incomplete or misrouted results before saving a conditional response.
function checkBatch(batch, ids, days) {
  const bad = Error('Unexpected history response. No partial results returned.')
  const remaining = new Set(ids.map(Number))
  if (!Array.isArray(batch?.data) || !Array.isArray(batch.missing) ||
      batch.currency !== 'USD' || batch.lane !== 'raw' ||
      ![days, Math.min(days,30)].includes(batch.days)) throw bad
  const money = n => n === null || (Number.isFinite(n) && n > 0)
  for (const row of batch.data) {
    if (!remaining.delete(row?.tcgplayerProductId) || !Array.isArray(row.history) ||
        row.market?.currency !== 'USD' || !money(row.market.price)) throw bad
    const retail = row.retailReference
    if (retail != null && (row.market.price !== null || row.referenceQuote ||
        retail.currency !== 'USD' || retail.basis !== 'retail' ||
        typeof retail.asOf !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(retail.asOf) ||
        !Number.isFinite(Date.parse(retail.asOf)) || new Date(retail.asOf).toISOString().slice(0,10) !== retail.asOf ||
        !Array.isArray(retail.prices) || !retail.prices.length || retail.prices.some(p =>
          typeof p?.source !== 'string' || !p.source || !['nonfoil','foil'].includes(p.finish) ||
          !Number.isFinite(p.price) || p.price <= 0))) throw bad
    let previous
    for (const p of row.history) {
      if (typeof p?.date !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(p.date) ||
          !Number.isFinite(Date.parse(p.date)) || new Date(p.date).toISOString().slice(0,10) !== p.date ||
          (previous && p.date >= previous) || typeof p.observed !== 'boolean' || !money(p.avg)) throw bad
      previous = p.date
    }
  }
  for (const id of batch.missing) if (!remaining.delete(id)) throw bad
  if (remaining.size) throw bad
}

function normalize(products, days) {
  if (!Array.isArray(products) || products.some(id => !['number','string'].includes(typeof id)))
    throw Error('Pass an array of TCGplayer product IDs.')
  const ids = [...new Set(products.map(String))]
  if (!ids.length || ids.some(x => !/^[1-9]\d{0,8}$/.test(x))) throw Error('Pass numeric TCGplayer product IDs.')
  if (!Number.isInteger(days) || days < 1 || days > 90) throw Error('Choose 1 to 90 days.')
  return ids
}

async function refresh(ids, days, key, recent) {
  async function get(route, group) {
    const saved = recent.get(route)
    for (let attempt = 0; attempt < 3; attempt++) {
      const res = await fetch('https://api.pull-price.com/v1/'+route, {
        redirect: 'error', signal: AbortSignal.timeout(30000),
        headers: {Authorization:'Bearer '+key, Accept:'application/json', 'User-Agent':'PullPrice-Tracker/1.2',
          ...(saved ? {'If-None-Match':saved.tag} : {})}
      })
      if (res.status === 304 && saved && res.headers.get('etag') === saved.tag)
        return structuredClone(saved.data)
      if (res.status === 200) {
        const data = await res.json()
        const tag = res.headers.get('etag')
        if (group) {
          checkBatch(data, group, window)
          recent.delete(route)
          if (tag) recent.set(route, {tag, data:structuredClone(data)})
          if (recent.size > 16) recent.delete(recent.keys().next().value)
        }
        return data
      }
      await res.body?.cancel()
      const hint = res.headers.get('retry-after')
      const seconds = hint === null ? 0 : /^\d+$/.test(hint) ? Number(hint) : Infinity
      const burst = res.status === 429 && hint !== null && res.headers.get('x-quota-remaining') !== '0'
      if ((!burst && ![502,503,504].includes(res.status)) || attempt === 2 || seconds > 65)
        throw Error('PullPrice HTTP '+res.status+'. Check your plan and remaining requests.')
      const delay = Math.max(1000 * seconds, 500 * 2 ** attempt) + Math.random() * 250
      await new Promise(resolve=>setTimeout(resolve,delay))
    }
  }
  // Every plan accepts two IDs. The API applies the key's history window.
  let size = 2, window = days
  if (ids.length > size) {
    const {plan,usage} = await get('me')
    size = plan?.historyBatchSize
    if (!Number.isSafeInteger(size) || size <= 0 || !Number.isSafeInteger(usage?.remaining) ||
        Math.ceil(ids.length / size) > usage.remaining) throw Error('Insufficient requests for this collection.')
    window = Math.min(days, plan.historyDays || 90)
  }
  const byProduct = new Map(), windows = new Map()
  for (let i=0;i<ids.length;i+=size) {
    const group = ids.slice(i,i+size)
    const result = await get('history?tcgplayer_ids='+group.join(',')+'&days='+window, group)
    const info = {requestedDays:days, days:result.days, windowLimited:result.days < days}
    for (const id of group) windows.set(id, info)
    for (const row of result.data) byProduct.set(String(row.tcgplayerProductId),row)
  }
  return ids.map(id => {
    const row = byProduct.get(id), info = windows.get(id)
    if (!row) return {...info,tcgplayerProductId:Number(id),status:'unknown_product',points:[]}
    const status = row.market.price != null ? 'quoted' : row.referenceQuote ? 'reference_only' :
      row.regionalQuote ? 'regional_only' : row.retailReference ? 'retail_only' : 'no_quote'
    // Only use points for this product and printing. Carried prices are flagged.
    return {...info,tcgplayerProductId:row.tcgplayerProductId,cardId:row.id,name:row.name,
      game:row.game,printing:row.printing,status,market:row.market,referenceQuote:row.referenceQuote,
      ...(row.regionalQuote ? {regionalQuote:row.regionalQuote} : {}),
      ...(row.retailReference ? {retailReference:row.retailReference} : {}),
      points:row.history.slice().reverse().map(p=>({date:p.date,usd:p.avg,observed:p.observed}))}
  })
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const ids = process.argv.slice(2)
  console.log(JSON.stringify(await loadCards(ids.length ? ids : [629110,633104],90), null, 2))
}
