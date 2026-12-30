// Offline lookup by identity. Only the explicit inventory export reads public pages.
import {readFileSync,writeFileSync,existsSync} from 'node:fs'
import {pathToFileURL} from 'node:url'
import {cardLinks,inventoryRows} from './card-link.mjs'

const snapshot='2026-12-30'
const rows=JSON.parse(readFileSync(new URL('./one-piece-don-'+snapshot+'.json',import.meta.url)))
const fold=s=>s.toLowerCase().replace(/[^a-z0-9]+/g,' ').trim()
const preview='https://api.pull-price.com/try?via=github&product='
const home='https://api.pull-price.com/one-piece-don-cards'
export function findDon(input){
  if(typeof input!=='string'||input.trim().length>80||!fold(input))throw Error('Use a name, release, event or TCGplayer ID.')
  const q=input.trim()
  const id=/^#?[0-9]+$/.test(q)&&!/^20\d\d$/.test(q)?q.replace(/^#/,''):null
  const edition=rows.some(r=>r[1]===q.toUpperCase())?q.toUpperCase():null
  const terms=fold(q).split(' ')
  const cards=rows.filter(([pid,set,title])=>id!==null?String(pid)===id:
    edition?set===edition:terms.every(t=>fold(set+' '+title).includes(t)))
    .map(([productId,release,name,slug,cardId,printing])=>({
      productId,release,name,cardId,printing,number:null,
      source:'https://www.tcgplayer.com/product/'+productId,
      url:slug?'https://pull-price.com/cards/onepiece/'+release+'/'+slug:null,
      preview:slug?preview+productId:null
    }))
  return {snapshot,directory:home,matches:cards.length,cards}
}

export function compareDon(ids){
  if(!Array.isArray(ids)||ids.length<1||ids.length>2||new Set(ids).size!==ids.length)
    throw Error('Choose one or two distinct product IDs.')
  const cards=ids.map(id=>{
    if(!Number.isSafeInteger(id)||id<10000||id>999999999)throw Error('Use a numeric product ID.')
    const result=findDon(String(id))
    const [card]=result.cards
    if(result.matches!==1||card.productId!==id||!card.url||!card.cardId||!card.printing)
      throw Error('No verified history link for this product in the directory.')
    return card
  })
  return {snapshot,cards,preview:cards[0].preview+(ids.length===2?'&compare='+ids[1]:''),
    inventory:'node one-piece-don.mjs --inventory '+ids.join(' ')}
}

export async function donInventory(ids){
  const {cards}=compareDon(ids)
  const live=await cardLinks(cards.map(c=>c.url))
  for(const [i,c] of cards.entries()){
    const r=live.cards[i]
    if(r.game!=='onepiece'||r.set!==c.release||r.number!==null||r.cardId!==c.cardId||
      r.productId!==c.productId||r.printing!==c.printing||r.preview!==c.preview)
      throw Error('Card identity or printing changed. Review the public card page.')
  }
  return inventoryRows(live)
}

if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
  try{
    const [mode,...args]=process.argv.slice(2)
    let result,save
    if(mode==='--inventory'&&args.at(-2)==='--save'){
      save=args.pop()
      args.pop()
      if(!save||save.startsWith('-')||existsSync(save))throw Error()
    }
    if(mode==='--inventory'||mode==='--compare'){
      if(args.some(v=>!/^[1-9][0-9]{4,8}$/.test(v)))throw Error()
      result=mode==='--inventory'?await donInventory(args.map(Number)):compareDon(args.map(Number))
    }else{
      if(!mode||mode.startsWith('-'))throw Error()
      result=findDon([mode,...args].join(' '))
    }
    const output=JSON.stringify(result,null,2)
    if(save)writeFileSync(save,output+'\n',{flag:'wx'})
    else console.log(output)
  }catch{
    console.error('No export. Try node one-piece-don.mjs Nami or --compare 677560 655898. For --inventory check both IDs, linked pages and finishes.')
    process.exitCode=1
  }
}
