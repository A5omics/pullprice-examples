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
// Accept only an explicit USD market property on this exact Product.
export function pageMarket(props,source,checkedUTC){
  const blank=status=>({source,checkedUTC,status,marketUsdCents:null})
  const rows=props.filter(p=>typeof p?.name==='string'&&p.name.startsWith('TCGplayer '))
  if(rows.length!==1)return blank('unverified_or_unsupported')
  const [p]=rows
  const date=/^TCGplayer market price on (\d{4}-\d{2}-\d{2})$/.exec(p.name)?.[1]
  if(!date)return blank('not_market')
  const stamp=Date.parse(date)
  if(p['@type']!=='PropertyValue'||!Number.isFinite(stamp)||new Date(stamp).toISOString().slice(0,10)!==date||
     date>checkedUTC||props.some(x=>x?.name==='Current price status'))return blank('unverified_or_unsupported')
  if(Date.parse(checkedUTC)-stamp>7*86400000||props.some(x=>x?.name==='Quote freshness'))return blank('too_old')
  if(typeof p.value!=='string'||!/^\$(?:0|[1-9]\d{0,2}(?:,\d{3})*)\.\d{2}$/.test(p.value))return blank('unverified_or_unsupported')
  const cents=Number(p.value.replace(/[$,.]/g,''))
  if(!Number.isSafeInteger(cents)||cents<=0)return blank('unverified_or_unsupported')
  return {source,checkedUTC,status:'quoted',asOf:date,basis:'market',marketUsdCents:cents}
}
// Dated European product guides have their own namespace. Never use a trend
// as a missing US quote or as evidence of a particular language or finish.
function regionalTrend(product,page,html){
  const props=product.additionalProperty
  if(!['magic','pokemon-japan'].includes(page.game)||'isRelatedTo' in product||'offers' in product||
    props.some(p=>/^(TCGplayer |Archived |Headline printing|Current price status)/.test(p?.name)))return null
  const rows=props.filter(p=>p?.name?.startsWith?.('Cardmarket '))
  if(rows.length!==3)return null
  try{
    const id=field(rows,'Cardmarket product ID')
    const scope=field(rows,'Cardmarket reference scope')
    const trend=rows.find(p=>p.name.startsWith('Cardmarket trend (EUR) on '))
    const asOf=trend?.name.match(/^Cardmarket trend \(EUR\) on (\d{4}-\d{2}-\d{2})$/)?.[1]
    const amount=field(rows,trend.name)
    const checkedUTC=new Date().toISOString().slice(0,10)
    if(!/^[1-9]\d{0,8}$/.test(id)||!/^€(?:0|[1-9]\d{0,7})\.\d{2}$/.test(amount)||
       !asOf||asOf>checkedUTC||new Date(asOf).toISOString().slice(0,10)!==asOf)return null
    const cents=Number(amount.slice(1).replace('.',''))
    const foil=scope==='Japanese foil'
    if(!cents||scope!==(page.set==='psal-2989'?'Product trend, not language-specific':
      page.game==='magic'&&foil?'Japanese foil':'Product trend')||
      !html.includes('<b>Cardmarket trend · '+amount+(foil?' · Japanese foil':'')+'</b>')||
      !html.includes('European guide for product #'+id+' on '+asOf+'.'))return null
    return {source:page.url,provider:'Cardmarket',productId:Number(id),currency:'EUR',basis:'trend',
      cents,scope,asOf,checkedUTC,methodology:'https://api.pull-price.com/docs#regional'}
  }catch{return null}
}
async function resolveCard(page,signal,withMarket,includeRegional){
  const {url}=page
  const response=await fetch(url,{redirect:'error',credentials:'omit',signal,
    headers:{Accept:'text/html','User-Agent':process.env.PULLPRICE_SYNTHETIC_CHECK==='1'?'PullPrice/1.0 (synthetic check)':'PullPrice-Card-Link/1.0'}})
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
  const number=field(product.additionalProperty,'Collector number',true)
  return {...page,cardId,productId:Number(id),name:product.name,setName:field(product.additionalProperty,'Set'),
    number,printing,
    ...(includeRegional?{regional:regionalTrend(product,page,html)}:{}),
    ...(withMarket?{market:number&&printing&&!('isRelatedTo' in product)
      ?pageMarket(product.additionalProperty,url,new Date().toISOString().slice(0,10))
      :{status:'unverified_or_unsupported',marketUsdCents:null}}:{}),
    preview:product.isRelatedTo?null:'https://api.pull-price.com/try?via=github&product='+id}
}
export async function cardLinks(inputs,{includeMarket=false,includeRegional=false}={}){
  requireMatch(Array.isArray(inputs) && inputs.length>=1 && inputs.length<=10)
  const pages=inputs.map(canonical)
  requireMatch(new Set(pages.map(p=>p.url)).size===pages.length)
  // Validate the whole selection before I/O. Read at most two pages concurrently.
  const controller=new AbortController()
  const timer=setTimeout(()=>controller.abort(),15000)
  const cards=[]
  try{
    let next=0
    async function worker(){
      while(next<pages.length&&!controller.signal.aborted){
        const i=next++
        cards[i]=await resolveCard(pages[i],controller.signal,includeMarket,includeRegional)
      }
    }
    await Promise.all([worker(),worker()])
    requireMatch(!controller.signal.aborted&&cards.length===pages.length)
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
    const includeMarket=args[0]==='--prices'
    const includeRegional=args[0]==='--regional'
    const result=await cardLinks(inventory||includeMarket||includeRegional?args.slice(1):args,{includeMarket,includeRegional})
    console.log(JSON.stringify(inventory?inventoryRows(result):result,null,2))
  }catch{
    console.error('No output. Check one to ten distinct HTTPS PullPrice card links. Inventory requires a headline finish for each card.')
    process.exitCode=1
  }
}
