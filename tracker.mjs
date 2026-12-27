// Node 20+ server-side only. Run node tracker.mjs 629110 633104
// Load PULLPRICE_KEY from your environment or a secret manager.
import { pathToFileURL } from 'node:url'

export async function loadCards(products, days = 30, key = process.env.PULLPRICE_KEY) {
  if (!key) throw Error('Set PULLPRICE_KEY on your server.')
  const ids = [...new Set(products.map(String))]
  if (!ids.length || ids.some(x => !/^[1-9]\d{0,8}$/.test(x))) throw Error('Pass numeric TCGplayer product IDs.')
  if (!Number.isInteger(days) || days < 1 || days > 90) throw Error('Choose 1 to 90 days.')
  async function get(route) {
    for (let attempt = 0; attempt < 3; attempt++) {
      const res = await fetch('https://api.pull-price.com/v1/'+route, {
        redirect: 'error', signal: AbortSignal.timeout(30000),
        headers: {Authorization:'Bearer '+key, Accept:'application/json', 'User-Agent':'PullPrice-Tracker/1.0'}
      })
      if (res.ok) return res.json()
      const wait = Number(res.headers.get('retry-after') || '61')
      if (res.status !== 429 || attempt === 2 || !Number.isFinite(wait) || wait > 65)
        throw Error('PullPrice HTTP '+res.status+'. Check your plan and remaining requests.')
      await new Promise(resolve=>setTimeout(resolve,Math.max(1,wait)*1000))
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
