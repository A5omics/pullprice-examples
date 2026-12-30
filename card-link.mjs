// Node.js 20+. Resolve a public card page once, then refresh by ID with inventory.mjs.
import {pathToFileURL} from 'node:url'

const origin='https://pull-price.com'
const limit=1024*1024
const uuid=/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/i
function requireMatch(ok){
  if(!ok)throw Error('Cannot verify a unique card identity. Check the printing in the PullPrice finder.')
}
function canonical(raw){
  requireMatch(typeof raw==='string' && raw.length<=2048 && !/[\p{C}\\]/u.test(raw))
  const path=raw.trim().split(/[?#]/,1)[0]
  const match=/^https:\/\/pull-price\.com\/cards\/([a-z0-9][a-z0-9-]{0,63})\/([A-Za-z0-9_-]{1,64})\/([A-Za-z0-9_-]{1,300})\/?$/.exec(path)
  requireMatch(match)
  const [,game,set,slug]=match
  return {url:origin+'/cards/'+game+'/'+set+'/'+slug,game,set}
}
function field(props,name,optional=false){
  requireMatch(Array.isArray(props))
  const matches=props.filter(p=>p?.name===name)
  if(optional&&!matches.length)return null
  const value=matches[0]?.value
  requireMatch(matches.length===1 && matches[0]['@type']==='PropertyValue' &&
      typeof value==='string' && value.trim() && value===value.trim() && !/\p{C}/u.test(value))
  return value
}
async function resolveCard(page,signal){
  const {url}=page
  const response=await fetch(url,{redirect:'error',credentials:'omit',signal,
    headers:{Accept:'text/html','User-Agent':'PullPrice-Card-Link/1.0'}})
  requireMatch(response.status===200 && response.headers.get('content-type')?.split(';')[0]==='text/html' &&
    Number(response.headers.get('content-length')??0)<=limit)
  const chunks=[]
  let size=0
  for await(const chunk of response.body){
    size+=chunk.length
    requireMatch(size<=limit)
    chunks.push(chunk)
  }
  const html=Buffer.concat(chunks).toString('utf8')
  const links=[...html.matchAll(/<link rel="canonical" href="([^"]+)">/g)]
  requireMatch(links.length===1 && links[0][1]===url)
  const products=[...html.matchAll(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/g)]
    .map(m=>JSON.parse(m[1])).filter(p=>p?.['@type']==='Product')
  const [product]=products
  requireMatch(products.length===1 && product.url===url && product['@id']===url+'#card' &&
    typeof product.name==='string' && product.name.trim())
  const cardId=field(product.identifier,'PullPrice card ID')
  const id=field(product.identifier,'TCGplayer product ID')
  requireMatch(uuid.test(cardId) && /^[1-9][0-9]{0,8}$/.test(id))
  // Only use this record's own identifiers. A related card has separate history.
  const printing=product.isRelatedTo?null:field(product.additionalProperty,'Headline printing',true)
  return {...page,cardId,productId:Number(id),name:product.name,setName:field(product.additionalProperty,'Set'),
    number:field(product.additionalProperty,'Collector number',true),printing,
    preview:product.isRelatedTo?null:'https://api.pull-price.com/try?via=github&product='+id}
}
export async function cardLinks(inputs){
  requireMatch(Array.isArray(inputs) && inputs.length>=1 && inputs.length<=2)
  const pages=inputs.map(canonical)
  requireMatch(new Set(pages.map(p=>p.url)).size===pages.length)
  // Both canonical paths are validated before either public read starts.
  const controller=new AbortController()
  const timer=setTimeout(()=>controller.abort(),15000)
  let cards
  try{
    cards=await Promise.all(pages.map(page=>resolveCard(page,controller.signal)))
  }finally{
    clearTimeout(timer)
    controller.abort()
  }
  for(const key of ['productId','cardId'])requireMatch(new Set(cards.map(c=>String(c[key]).toLowerCase())).size===cards.length)
  const result={cards}
  if(cards.length===2 && cards.every(c=>c.preview))result.comparisonPreview=cards[0].preview+'&compare='+cards[1].productId
  return result
}
export function inventoryRows({cards}){
  return cards.map(({productId,cardId,game,printing})=>{
    if(!printing)throw Error('No confirmed headline finish. Check the card manually before importing.')
    return {productId,cardId,game,printing,quantity:1}
  })
}
if(process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href){
  try{
    const args=process.argv.slice(2)
    const inventory=args[0]==='--inventory'
    const result=await cardLinks(inventory?args.slice(1):args)
    console.log(JSON.stringify(inventory?inventoryRows(result):result,null,2))
  }catch{
    console.error('No output. Check one or two distinct HTTPS PullPrice card links. Inventory requires a headline finish for each card.')
    process.exitCode=1
  }
}
