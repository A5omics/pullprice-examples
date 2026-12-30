// Identity only. No requests, credentials or prices in the public MCP server.
import {readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'

const file = new URL('../japanese-ids-2026-12-30.json',import.meta.url)
const indexes = {tcgplayer:new Map(),cardmarket:new Map()}
let loaded = false

function load() {
  if (loaded) return
  const bytes = readFileSync(file)
  if (createHash('sha256').update(bytes.toString('utf8').replaceAll('\r\n','\n')).digest('hex') !== '1d9ed02ac9cae9f0d1af4d3298ab2d23f20a38bbd1524e68a2179012df30bac2')
    throw Error('Check the Japanese ID directory revision.')
  const rows = JSON.parse(bytes)
  for (const row of rows) {
    for (const [market,index] of Object.entries(indexes)) {
      const id = row[market+'ProductId']
      if (!Number.isSafeInteger(id) || id<1 || id>999999999 || index.has(id))
        throw Error('Invalid Japanese marketplace ID.')
      index.set(id,row)
    }
  }
  loaded = true
}

export function japaneseMatches({market,ids}) {
  if (!Object.hasOwn(indexes,market) || !Array.isArray(ids) || ids.length<1 || ids.length>10 ||
      new Set(ids).size!==ids.length || ids.some(id=>!Number.isSafeInteger(id)||id<1||id>999999999))
    throw Error('Use 1 to 10 distinct IDs from one marketplace.')
  load()
  const products = ids.map(inputId=>{
    const row = indexes[market].get(inputId)
    if (!row) return {inputId,status:'outside_sample'}
    const {tcgplayerProductId,cardmarketProductId,cardId,name,number,setCode,cardUrl} = row
    return {inputId,status:'matched',tcgplayerProductId,cardmarketProductId,cardId,name,
      collectorNumber:number,setCode,cardUrl,
      preview:'https://api.pull-price.com/try?via=github&product='+tcgplayerProductId}
  })
  const complete = products.every(p=>p.status==='matched')
  const tcg = products.map(p=>p.tcgplayerProductId)
  return {game:'pokemon-japan',sampleDate:'2026-12-30',market,products,
    next:complete?{
      observedHistory:'node history-report.mjs '+tcg.join(' '),
      ...(tcg.length<=2?{resolvePublicCardLinks:{urls:products.map(p=>p.cardUrl)}}:{}),
      guidance:'Confirm identity and printing first. Run the optional command from mcp with a local PULLPRICE_KEY. It consumes API requests. Compare card IDs and use only observed averages. Listings may be included.'
    }:null,
    note:'Identity only. An unmatched ID is outside this sample of 421 products. Never treat a Cardmarket ID as a TCGplayer ID.',
    source:'https://github.com/cardcorpus/pokemon-card-dataset',license:'https://creativecommons.org/licenses/by/4.0/'}
}
