// Node 20+. Pass cached Lorcast cards or TCGCSV price rows, not your database credentials.
import { pathToFileURL } from 'node:url'
import { readFile } from 'node:fs/promises'
import { loadCards } from './tracker.mjs'

export async function joinHistory(source, game, rows, days = 30, key = process.env.PULLPRICE_KEY) {
  if (!Array.isArray(rows)) throw Error('Pass an array of cached records.')
  if (source !== 'tcgcsv' && source !== 'lorcast') throw Error('Choose lorcast or tcgcsv.')
  if (!game || (source === 'lorcast' && game !== 'lorcana-tcg')) throw Error('Check the game code.')
  const records = rows.map((row, index) => {
    const raw = source === 'lorcast' ? row?.tcgplayer_id : row?.productId
    const id = /^[1-9]\d{0,8}$/.test(String(raw)) ? Number(raw) : null
    const printing = source === 'tcgcsv' ? row?.subTypeName : null
    return {index, id, printing}
  })
  const ids = records.map(r => r.id).filter(Boolean)
  const data = ids.length ? await loadCards(ids, days, key) : []
  const byProduct = new Map(data.map(card => [card.tcgplayerProductId, card]))
  return records.map(({index, id, printing}) => {
    const card = byProduct.get(id)
    const empty = status => ({index, tcgplayerProductId:id, status, points:[]})
    if (!id) return empty('missing_id')
    if (!card || card.status === 'unknown_product') return empty('unknown_product')
    if (card.game !== game) return empty('game_mismatch')
    if (card.status !== 'quoted') return empty(card.status)
    if (source === 'tcgcsv' && (!printing || printing !== card.printing)) return empty('check_printing')
    return {index, ...card}
  })
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const [source, game, path] = process.argv.slice(2)
  if (!path) throw Error('Run node join.mjs lorcast lorcana-tcg cards.json or node join.mjs tcgcsv pokemon prices.json')
  const data = JSON.parse(await readFile(path, 'utf8'))
  const rows = Array.isArray(data) ? data : Array.isArray(data?.results) ? data.results : [data]
  console.log(JSON.stringify(await joinHistory(source, game, rows), null, 2))
}
