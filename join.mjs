// Node 20+. Pass cached Lorcast cards or TCGCSV price rows, not your database credentials.
import { createHash } from 'node:crypto'
import { pathToFileURL } from 'node:url'
import { readFile } from 'node:fs/promises'
import { createTracker } from './tracker.mjs'

export function joinHistory(source, game, rows, days = 30, key = process.env.PULLPRICE_KEY) {
  return createCatalogJoin(key)(source, game, rows, days)
}

function prepare(source, game, rows) {
  if (!Array.isArray(rows)) throw Error('Pass an array of cached records.')
  if (source !== 'tcgcsv' && source !== 'lorcast') throw Error('Choose lorcast or tcgcsv.')
  if (typeof game !== 'string' || !/^[a-zA-Z0-9][a-zA-Z0-9-]{0,63}$/.test(game) ||
      (source === 'lorcast' && game !== 'lorcana-tcg')) throw Error('Check the game code.')
  const records = rows.map((row, index) => {
    const raw = source === 'lorcast' ? row?.tcgplayer_id : row?.productId
    const id = ['string','number'].includes(typeof raw) && /^[1-9]\d{0,8}$/.test(String(raw)) ? Number(raw) : null
    const printing = source === 'tcgcsv' ? row?.subTypeName : null
    const issue = !id ? 'missing_id' :
      source === 'tcgcsv' && (typeof printing !== 'string' || !printing.trim()) ? 'check_printing' : null
    return {index, id, printing, issue}
  })
  const ids = [...new Set(records.filter(r => !r.issue).map(r => r.id))]
  return {records, ids}
}

// No key or requests. Availability and exact matches require a live lookup.
export function checkCatalog(source, game, rows) {
  const {records, ids} = prepare(source, game, rows)
  const issues = records.filter(r => r.issue).map(({index, issue}) => ({index, status:issue}))
  const ready = records.length - issues.length
  return {source, game, rows:records.length, ready, distinctProducts:ids.length,
    reusedRows:ready - ids.length, planLookup:ids.length > 2, issues}
}

// Bind a local selection to the import fields, never to private notes or the key.
function selectionFor(source, game, rows, indexes) {
  const {records} = prepare(source, game, rows)
  if (!Array.isArray(indexes) || indexes.length > 2 ||
      indexes.some(i => !Number.isSafeInteger(i) || i < 0 || i >= records.length || records[i].issue))
    throw Error('Choose one or two eligible row indexes. Run --check to locate issues.')
  const selected = indexes.length ? indexes.map(i => records[i]) : records.filter(r => !r.issue)
  const chosen = [...new Set(selected.map(r => r.id))]
  if (!chosen.length) throw Error('No eligible products. Run --check and correct the listed rows.')
  if (chosen.length > 2) throw Error('Choose one or two zero-based row indexes after --preview, for example --preview 0 1.')
  const fingerprint = createHash('sha256').update(JSON.stringify([source,game,selected])).digest('hex')
  const selection = (indexes.length ? indexes.join(',') : 'eligible') + '.' + fingerprint
  return {chosen, selected, selection}
}

// Explicit opt-in. Only the selected numeric IDs may enter a preview URL.
export function previewCatalog(source, game, rows, indexes = []) {
  const {chosen,selected,selection} = selectionFor(source,game,rows,indexes)
  const preview = 'https://api.pull-price.com/try?via=github&product=' + chosen.join('&compare=')
  return {preview, signup:preview+'#selected-api', distinctProducts:chosen.length,
    selectedRows:selected.length, selection,
    next:'Open preview and choose Show prices. Confirm the game and printing. Only product IDs are sent when you open the link. Open signup and set PULLPRICE_KEY locally. Replace --preview and its indexes with --selected followed by the selection value to fetch only these rows.'}
}

// Check the current file before requesting anything. Never fall back to the full catalog.
export async function joinSelected(source, game, rows, selection, days = 30, key = process.env.PULLPRICE_KEY) {
  const match = typeof selection === 'string' && /^(eligible|[0-9]{1,10}(?:,[0-9]{1,10})?)\.[a-f0-9]{64}$/.exec(selection)
  if (!match) throw Error('Pass the selection value from --preview after --selected.')
  const indexes = match[1] === 'eligible' ? [] : match[1].split(',').map(Number)
  const plan = selectionFor(source,game,rows,indexes)
  if (plan.selection !== selection) throw Error('Catalog selection changed. Run --preview again before requesting history.')
  const data = await joinHistory(source,game,plan.selected.map(r=>rows[r.index]),days,key)
  return data.map((row,i)=>({...row,index:plan.selected[i].index}))
}

// Create a separate instance per account. Keep the last 16 history batches
// for conditional requests. Always reapply local finish and game checks.
export function createCatalogJoin(key = process.env.PULLPRICE_KEY) {
  let read
  return async function join(source, game, rows, days = 30) {
    const {records, ids} = prepare(source, game, rows)
    if (!Number.isInteger(days) || days < 1 || days > 90) throw Error('Choose 1 to 90 days.')
    if (ids.length) read ??= createTracker(key)
    const data = ids.length ? await read(ids, days) : []
    // A 304 can reuse a dated store reference across UTC midnight.
    const checkedUTC = new Date(Date.now()).toISOString().slice(0,10)
    const byProduct = new Map(data.map(card => [card.tcgplayerProductId, card]))
    return records.map(({index, id, printing, issue}) => {
      if (issue) return {index, tcgplayerProductId:id, status:issue, points:[]}
      const card = byProduct.get(id)
      const empty = status => ({index, tcgplayerProductId:id, status, points:[],
        ...(card ? {requestedDays:card.requestedDays, days:card.days, windowLimited:card.windowLimited} : {})})
      if (!card || card.status === 'unknown_product') return empty('unknown_product')
      if (card.game !== game) return empty('game_mismatch')
      if (source === 'lorcast') return {index, ...structuredClone(card)}

      // A reference can describe another finish. Only attach observations
      // and the headline quote when their own printing matches as well.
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
      if (prices?.length) {
        const ageDays = (Date.parse(checkedUTC) - Date.parse(card.retailReference.asOf)) / 86400000
        if (!Number.isSafeInteger(ageDays) || ageDays < 0)
          throw Error('Retail date is ahead of the current UTC day. Check the system clock and source date.')
        out.retailReference.prices = structuredClone(prices)
        out.retailFreshness = {checkedUTC, ageDays, reviewRequired:ageDays > 2}
      } else delete out.retailReference
      out.status = out.market.price != null ? 'quoted' : exactArchive ? 'reference_only' :
        regional ? 'regional_only' : prices?.length ? 'retail_only' : 'no_quote'
      return out
    })
  }
}

async function main() {
  const [source, game, path, mode, ...extra] = process.argv.slice(2)
  if (!path) throw Error('Run node join.mjs lorcast lorcana-tcg cards.json or node join.mjs tcgcsv pokemon prices.json')
  if (mode === '--selected') {
    if (extra.length !== 1) throw Error('Supply exactly one selection from --preview.')
  } else if (mode !== undefined && mode !== '--preview' && (mode !== '--check' || extra.length)) {
    throw Error('Use --check or --preview, --selected with a selection, or omit the flag for a full import.')
  }
  if (mode === '--preview' && extra.some(x => !/^(0|[1-9][0-9]*)$/.test(x))) throw Error('Use zero-based row indexes after --preview.')
  let data
  try { data = JSON.parse(await readFile(path, 'utf8')) }
  catch { throw Error('Cannot read catalog JSON. Check the local file and JSON syntax.') }
  const rows = Array.isArray(data) ? data : Array.isArray(data?.results) ? data.results : [data]
  if (mode === '--check') return checkCatalog(source, game, rows)
  if (mode === '--preview') return previewCatalog(source, game, rows, extra.map(Number))
  if (mode === '--selected') {
    if (!process.env.PULLPRICE_KEY) throw Error('Open signup from --preview and set PULLPRICE_KEY locally before using --selected.')
    return joinSelected(source, game, rows, extra[0])
  }
  if (!process.env.PULLPRICE_KEY && checkCatalog(source, game, rows).ready)
    throw Error('No API key. Append --preview for a free browser link or --check for private counts. For a live import, get a key at https://api.pull-price.com/signup?via=github and set PULLPRICE_KEY locally.')
  return joinHistory(source, game, rows)
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try { console.log(JSON.stringify(await main(), null, 2)) }
  catch (error) {
    console.error(error.message)
    process.exitCode = 1
  }
}
