// Node 20+. Pass cached Lorcast cards or TCGCSV price rows, not your database credentials.
import { pathToFileURL } from 'node:url'
import { readFile } from 'node:fs/promises'
import { createTracker } from './tracker.mjs'

export function joinHistory(source, game, rows, days = 30, key = process.env.PULLPRICE_KEY) {
  return createCatalogJoin(key)(source, game, rows, days)
}

// Create a separate instance per account. Keep the last 16 history batches
// for conditional requests. Always reapply local finish and game checks.
export function createCatalogJoin(key = process.env.PULLPRICE_KEY) {
  let read
  return async function join(source, game, rows, days = 30) {
    if (!Array.isArray(rows)) throw Error('Pass an array of cached records.')
    if (source !== 'tcgcsv' && source !== 'lorcast') throw Error('Choose lorcast or tcgcsv.')
    if (typeof game !== 'string' || !/^[a-zA-Z0-9][a-zA-Z0-9-]{0,63}$/.test(game) ||
        (source === 'lorcast' && game !== 'lorcana-tcg')) throw Error('Check the game code.')
    if (!Number.isInteger(days) || days < 1 || days > 90) throw Error('Choose 1 to 90 days.')
    const records = rows.map((row, index) => {
      const raw = source === 'lorcast' ? row?.tcgplayer_id : row?.productId
      const id = ['string','number'].includes(typeof raw) && /^[1-9]\d{0,8}$/.test(String(raw)) ? Number(raw) : null
      const printing = source === 'tcgcsv' ? row?.subTypeName : null
      return {index, id, printing}
    })
    const ids = [...new Set(records.map(r => r.id).filter(Boolean))]
    if (ids.length) read ??= createTracker(key)
    const data = ids.length ? await read(ids, days) : []
    const byProduct = new Map(data.map(card => [card.tcgplayerProductId, card]))
    return records.map(({index, id, printing}) => {
      const card = byProduct.get(id)
      const empty = status => ({index, tcgplayerProductId:id, status, points:[],
        ...(card ? {requestedDays:card.requestedDays, days:card.days, windowLimited:card.windowLimited} : {})})
      if (!id) return empty('missing_id')
      if (!card || card.status === 'unknown_product') return empty('unknown_product')
      if (card.game !== game) return empty('game_mismatch')
      if (source === 'lorcast') return {index, ...structuredClone(card)}

      // A reference can describe another finish. Only attach observations
      // and the headline quote when their own printing matches as well.
      if (typeof printing !== 'string' || !printing.trim()) return empty('check_printing')
      const same = card.printing === printing
      const archive = card.referenceQuote
      const exactArchive = archive?.productId === id && archive.printing === printing
      const finish = printing === 'Normal' ? 'nonfoil' : printing === 'Foil' ? 'foil' : null
      const prices = finish ? card.retailReference?.prices.filter(p => p.finish === finish) : null
      const regional = finish && card.regionalQuote?.finish === finish
      if (!same && !exactArchive && !prices?.length && !regional) return empty('check_printing')

      const out = {index, ...structuredClone(card)}
      if (!same) {
        out.printing = printing
        out.points = []
        out.market = {currency:'USD', price:null, asOf:null, printing:null, basis:null}
      }
      if (!exactArchive) out.referenceQuote = null
      if (!regional) delete out.regionalQuote
      if (prices?.length) out.retailReference.prices = structuredClone(prices)
      else delete out.retailReference
      out.status = out.market.price != null ? 'quoted' : exactArchive ? 'reference_only' :
        regional ? 'regional_only' : prices?.length ? 'retail_only' : 'no_quote'
      return out
    })
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const [source, game, path] = process.argv.slice(2)
  if (!path) throw Error('Run node join.mjs lorcast lorcana-tcg cards.json or node join.mjs tcgcsv pokemon prices.json')
  const data = JSON.parse(await readFile(path, 'utf8'))
  const rows = Array.isArray(data) ? data : Array.isArray(data?.results) ? data.results : [data]
  console.log(JSON.stringify(await joinHistory(source, game, rows), null, 2))
}
