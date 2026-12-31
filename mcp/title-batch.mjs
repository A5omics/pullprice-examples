// Only exact, unique directory titles can become actionable product IDs.
// Match the live identity again before committing any automatic batch.
import {discover,productId} from './discover.mjs'

export function batchSelection(values) {
  const titles=new Map()
  const ids=values.map(value=>{
    const id=productId(value)
    if (id) return id
    if (typeof value!=='string') return null
    // Resolve a pasted link against local identities only. Never pass a URL
    // or any tracking parameters to a reader or a history command.
    const card=value.trim().startsWith('https://pull-price.com/cards/')
    if (!card && !value.trim().endsWith(' | PullPrice')) return null
    const found=discover({by:card?'card':'name',value})
    if (found.matches!==1) return null
    const candidate=found.candidates[0]
    const printing=card?undefined:/ · (Cold Foil|Normal) · /.exec(value)?.[1]
    const key=String(candidate.tcgplayerProductId)
    titles.set(key,{candidate,printing})
    return key
  })
  if (!ids.length || ids.length>10 || ids.includes(null) || new Set(ids).size!==ids.length)
    throw Error('Use distinct product IDs, TCGplayer product links or PullPrice card URLs or complete titles from the seven public sets.')
  return {ids,titles}
}

export function verifyTitles(titles,products) {
  for (const p of products) {
    const expected=titles.get(String(p.tcgplayerProductId))
    if (!expected) continue
    const {candidate,printing}=expected
    if (!['tcgplayerProductId','edition','card','name','collectorNumber','preview'].every(k=>candidate[k]===p[k]) ||
        p.source!=='https://api.pull-price.com/prices/'+candidate.edition+'.csv' ||
        (printing && printing!==p.printing))
      throw Error('The live printing does not match the selected card. Check the card page before quoting.')
  }
}
