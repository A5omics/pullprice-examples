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
  return (products, days = 30) => refresh(products, days, key, recent)
}

async function refresh(products, days, key, recent) {
  const ids = [...new Set(products.map(String))]
  if (!ids.length || ids.some(x => !/^[1-9]\d{0,8}$/.test(x))) throw Error('Pass numeric TCGplayer product IDs.')
  if (!Number.isInteger(days) || days < 1 || days > 90) throw Error('Choose 1 to 90 days.')
  async function get(route) {
    const saved = recent.get(route)
    for (let attempt = 0; attempt < 3; attempt++) {
      const res = await fetch('https://api.pull-price.com/v1/'+route, {
        redirect: 'error', signal: AbortSignal.timeout(30000),
        headers: {Authorization:'Bearer '+key, Accept:'application/json', 'User-Agent':'PullPrice-Tracker/1.1',
          ...(saved ? {'If-None-Match':saved.tag} : {})}
      })
      if (res.status === 304 && saved && res.headers.get('etag') === saved.tag)
        return structuredClone(saved.data)
      if (res.status === 200) {
        const data = await res.json()
        const tag = res.headers.get('etag')
        if (route !== 'me') {
          if (!Array.isArray(data?.data)) throw Error('Unexpected history response.')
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
  const {plan,usage} = await get('me')
  const size = plan.historyBatchSize
  if (!Number.isInteger(size) || size <= 0 || Math.ceil(ids.length / size) > usage.remaining)
    throw Error('Insufficient requests for this collection.')
  const window = Math.min(days,plan.historyDays || 90)
  const byProduct = new Map()
  for (let i=0;i<ids.length;i+=size) {
    const result = await get('history?tcgplayer_ids='+ids.slice(i,i+size).join(',')+'&days='+window)
    for (const row of result.data) byProduct.set(String(row.tcgplayerProductId),row)
  }
  return ids.map(id => {
    const row = byProduct.get(id)
    if (!row) return {tcgplayerProductId:Number(id),status:'unknown_product',points:[]}
    const status = row.market.price != null ? 'quoted' : row.referenceQuote ? 'reference_only' : 'no_quote'
    // Only use points for this product and printing. Carried prices are flagged.
    return {tcgplayerProductId:row.tcgplayerProductId,cardId:row.id,name:row.name,
      game:row.game,printing:row.printing,status,market:row.market,referenceQuote:row.referenceQuote,
      points:row.history.slice().reverse().map(p=>({date:p.date,usd:p.avg,observed:p.observed}))}
  })
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const ids = process.argv.slice(2)
  console.log(JSON.stringify(await loadCards(ids.length ? ids : [629110,633104],90), null, 2))
}
