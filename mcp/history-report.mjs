// Standalone authenticated client. The public MCP server never imports this file.
import {pathToFileURL} from 'node:url'
import {loadCards} from '../tracker.mjs'

export async function observedHistory(ids) {
  if (!Array.isArray(ids) || ids.length<1 || ids.length>10 || new Set(ids).size!==ids.length ||
      ids.some(id=>typeof id!=='string'||!/^[1-9][0-9]{0,8}$/.test(id)))
    throw Error('Pass 1 to 10 distinct numeric TCGplayer product IDs.')
  const rows=await loadCards(ids,30)
  return rows.map(({tcgplayerProductId,cardId,name,game,printing,days,status,points})=>({
    tcgplayerProductId,cardId,name,game,printing,days,quoteStatus:status,
    observations:points.filter(p=>p.observed&&p.usd!==null).map(({date,usd})=>({date,usd}))
  }))
}

if (process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href) {
  try {
    const rows=await observedHistory(process.argv.slice(2))
    console.log(JSON.stringify(rows,null,2))
  } catch(error) {
    const message=String(error.message)
    console.error(/^(Pass 1 to 10 distinct|Set PULLPRICE_KEY|PullPrice HTTP [0-9]{3}\.|Insufficient requests for this collection)/.test(message)
      ? message : 'Could not verify the full history response. Check your connection and retry.')
    process.exitCode=1
  }
}
