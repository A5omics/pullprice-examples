// Node.js 20+. Run node inventory.mjs inventory.json with PULLPRICE_KEY set.
import {readFile} from 'node:fs/promises'
import {pathToFileURL} from 'node:url'

const uuid=/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/i
const excluded=new Set(['too_old','reference_only','regional_only','no_quote','invalid_date','not_market','unspecified'])
function verify(ok) {
  if(!ok) throw Error('Unexpected quote response. No subtotal returned.')
}
function integer(value) {
  if(!Number.isSafeInteger(value)) throw Error('Inventory exceeds safe integer range.')
  return value
}

function check(batch,ids,maxAgeDays) {
  verify(batch?.marketOnly===true && batch.maxAgeDays===maxAgeDays &&
    batch.currency==='USD' && batch.source==='tcgcsv_tcgplayer' &&
    Array.isArray(batch.data) && Array.isArray(batch.missing) && batch.total===batch.data.length)
  const pending=new Set(ids)
  let count=0
  for(const row of batch.data) {
    verify(pending.delete(row?.tcgplayerProductId) && typeof row.id==='string' && uuid.test(row.id) &&
      typeof row.game==='string' && row.game.length>0)
    if(row.status==='quoted') {
      const cents=Math.round(row.price*100)
      verify(row.basis==='market' && typeof row.printing==='string' && row.printing.trim() &&
        Number.isSafeInteger(cents) && cents>0 && cents/100===row.price && row.price===row.sourcePrice)
      count++
    } else verify(excluded.has(row.status) && row.price===null)
  }
  for(const id of batch.missing) verify(pending.delete(id))
  verify(!pending.size && count===batch.quoted)
}

// Validate all local rows before the first call. Only unique product IDs and
// quote policy go in the query string. Keep quantities and expected IDs local.
export async function valueInventory(rows,{maxAgeDays=7,key=process.env.PULLPRICE_KEY}={}) {
  if(!Array.isArray(rows)||!rows.length||!Number.isInteger(maxAgeDays)||maxAgeDays<0||maxAgeDays>7)
    throw Error('Supply at least one item and a freshness limit of 0 to 7 days.')
  const items=rows.map((row,i)=>{
    const {productId,game,printing,quantity,cardId}=row??{}
    if(!Number.isInteger(productId)||productId<1||productId>999999999||
       !Number.isInteger(quantity)||quantity<1||quantity>1000000||
       typeof game!=='string'||!/^[a-z0-9][a-z0-9-]{0,63}$/.test(game)||
       typeof printing!=='string'||!printing.trim()||printing!==printing.trim()||
       (cardId!==undefined&&(typeof cardId!=='string'||!uuid.test(cardId))))
      throw Error('Check productId, game, printing, quantity and cardId on row '+(i+1)+'.')
    return {productId,game,printing,quantity,cardId}
  })
  if(typeof key!=='string'||!/^[!-~]+$/.test(key)) throw Error('Set PULLPRICE_KEY in the server environment.')
  const ids=[...new Set(items.map(r=>r.productId))]
  const quotes=new Map()
  for(let i=0;i<ids.length;i+=100){
    const group=ids.slice(i,i+100)
    const url='https://api.pull-price.com/v1/quotes?market_only=true&max_age_days='+maxAgeDays+'&tcgplayer_ids='+group.join(',')
    const response=await fetch(url,{headers:{Authorization:'Bearer '+key,Accept:'application/json',
      'User-Agent':'PullPrice-Inventory/1.0'},signal:AbortSignal.timeout(20000),redirect:'error'})
    if(!response.ok)throw Error('Quotes HTTP '+response.status+'. No subtotal returned.')
    const batch=await response.json()
    check(batch,group,maxAgeDays)
    for(const q of batch.data)quotes.set(q.tcgplayerProductId,q)
  }

  // One UTC cutoff across every batch, even when a run crosses midnight.
  const today=Math.floor(Date.now()/86400000)
  let copies=0,quotedCopies=0,subtotal=0
  const data=items.map(item=>{
    const q=quotes.get(item.productId)
    copies=integer(copies+item.quantity)
    const blank=status=>({...item,status,unitCents:null,lineCents:null})
    if(!q)return blank('unknown_product')
    if(q.game!==item.game)return blank('game_mismatch')
    if(item.cardId && q.id.toLowerCase()!==item.cardId.toLowerCase())return blank('card_mismatch')
    if(q.status!=='quoted')return blank(q.status)
    if(q.printing!==item.printing)return blank('printing_mismatch')
    const time=Date.parse(q.asOf)
    if(typeof q.asOf!=='string'||!Number.isFinite(time)||new Date(time).toISOString().slice(0,10)!==q.asOf||
       time/86400000>today)return blank('invalid_date')
    if(today-time/86400000>maxAgeDays)return blank('too_old')
    const unitCents=Math.round(q.price*100),lineCents=integer(unitCents*item.quantity)
    subtotal=integer(subtotal+lineCents)
    quotedCopies=integer(quotedCopies+item.quantity)
    return {...item,cardId:q.id,status:'quoted',asOf:q.asOf,unitCents,lineCents}
  })
  return {currency:'USD',source:'tcgcsv_tcgplayer',maxAgeDays,uniqueProducts:ids.length,
    copies,quotedCopies,excludedCopies:copies-quotedCopies,complete:copies===quotedCopies,
    subtotalCents:quotedCopies?subtotal:null,data}
}

if(process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href){
  try {
    if(process.argv.length!==3)throw Error('Run node inventory.mjs inventory.json')
    const input=JSON.parse(await readFile(process.argv[2],'utf8'))
    console.log(JSON.stringify(await valueInventory(input),null,2))
  } catch(error) {
    console.error(error instanceof SyntaxError?'Invalid JSON. No subtotal returned.':error.message)
    process.exitCode=1
  }
}
