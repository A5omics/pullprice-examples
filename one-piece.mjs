// Node 20+. The printed number alone cannot distinguish alternate art and reprints.
import {readFileSync} from 'node:fs'
import {pathToFileURL} from 'node:url'
import {cardLinks,inventoryRows} from './card-link.mjs'

const rows=JSON.parse(readFileSync(new URL('one-piece-2026-12-30.json',import.meta.url)))
const snapshot='2026-12-30'
const preview='https://api.pull-price.com/try?via=github&product='
export function variants(input,set){
  if(typeof input!=='string'||!/^OP[0-9]{2}-[0-9]{3}$/i.test(input)||
    (set!==undefined&&(typeof set!=='string'||!/^[-a-z0-9_]{1,64}$/i.test(set))))
    throw Error('Use the exact printed code, for example OP05-119, and optionally the release set OP-05.')
  const number=input.toUpperCase()
  const all=rows.filter(row=>row[0]===number)
  const cards=all.filter(row=>set===undefined||row[1]===set.toUpperCase())
    .map(([,release,name,slug,cardId,productId,idStatus])=>({
      release,name,cardId,productId,idStatus,
      url:'https://pull-price.com/cards/onepiece/'+release+'/'+slug,
      preview:idStatus==='unique'?preview+productId:null
    }))
  return {snapshot,number,allReleases:all.length,matches:cards.length,cards}
}

// Recheck selected public pages. Never choose the first result or a related product.
async function reviewedCards(number,ids,includeMarket){
  if(!Array.isArray(ids)||ids.length<1||ids.length>2||new Set(ids).size!==ids.length)
    throw Error('Confirm one or two distinct product IDs for the same printed number.')
  const result=variants(number)
  const selected=ids.map(id=>{
    const matches=result.cards.filter(c=>c.productId===id)
    if(matches.length!==1||matches[0].idStatus!=='unique')
      throw Error('Product ID missing, shared or outside this printed number. Review the card links.')
    return matches[0]
  })
  const live=await cardLinks(selected.map(c=>c.url),{includeMarket})
  for(const [i,card] of live.cards.entries()){
    const c=selected[i]
    if(card.number!==result.number||card.cardId!==c.cardId||card.productId!==c.productId||
      card.game!=='onepiece'||card.set!==c.release||!card.printing||!card.preview)
      throw Error('Card identity or finish unavailable. Review the card links before importing.')
  }
  return live
}

export async function selectedInventory(number,ids){
  return inventoryRows(await reviewedCards(number,ids,false))
}

// Keep the sign in caller order. Even two valid market quotes may be from
// different days, in which case a like-date difference is unknown.
export async function comparePrintings(number,ids){
  if(!Array.isArray(ids)||ids.length!==2)throw Error('Choose exactly two product IDs.')
  const {cards,comparisonPreview}=await reviewedCards(number,ids,true)
  const [first,second]=cards.map(c=>c.market)
  const date=first.status==='quoted'&&second.status==='quoted'&&first.asOf===second.asOf
    ? first.asOf : null
  return {
    number:cards[0].number,cards,
    comparisonDate:date,
    secondMinusFirstUsdCents:date?second.marketUsdCents-first.marketUsdCents:null,
    comparisonPreview,
    historyPath:'/v1/history?tcgplayer_ids='+ids.join(',')+'&days=30',
  }
}

if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
  try{
    const [first,...rest]=process.argv.slice(2)
    let data
    if(first==='--inventory'||first==='--compare'){
      const [number,...ids]=rest
      if(ids.some(id=>!/^[1-9][0-9]{0,8}$/.test(id)))throw Error()
      const run=first==='--compare'?comparePrintings:selectedInventory
      data=await run(number,ids.map(Number))
    }else{
      if(rest.length>1)throw Error()
      data=variants(first,rest[0])
    }
    console.log(JSON.stringify(data,null,2))
  }catch{
    console.error('No results exported. Try node one-piece.mjs OP05-119 [OP-05]. For --compare use two IDs. For either live command check the number, distinct IDs, live pages and finishes.')
    process.exitCode=1
  }
}
