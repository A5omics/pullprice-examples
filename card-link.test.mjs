import test from 'node:test'
import assert from 'node:assert/strict'
import {cardLinks,inventoryRows} from './card-link.mjs'
import {valueInventory} from './inventory.mjs'
const urls=['https://pull-price.com/cards/pokemon/prize-pack-series-cards-22880/dodrio-085-165-cosmos-holo-085-165',
  'https://pull-price.com/cards/pokemon/mew-23237/dodrio-085-165']
const products=[565454,516654]
const ids=['77946dc2-4d7c-4b7d-8b11-e3a1ce36c316','9f0a1519-ce0d-4b76-bfa0-49b5cfa1feb6']
const prop=(name,value)=>({'@type':'PropertyValue',name,value})
function product(i){
  return {'@type':'Product',url:urls[i],'@id':urls[i]+'#card',name:'Dodrio',
    identifier:[prop('TCGplayer product ID',String(products[i])),prop('PullPrice card ID',ids[i])],
    additionalProperty:[prop('Set',i?'151':'Prize Pack'),prop('Collector number','085/165'),prop('Headline printing','Holofoil')]}
}
const markup=(p)=>'<link rel="canonical" href="'+p.url+'"><script type="application/ld+json">'+JSON.stringify(p)+'</script>'
const html=s=>new Response(s,{headers:{'content-type':'text/html; charset=utf-8'}})
test('accept only distinct card paths and validate every input before fetching',async t=>{
  const mock=t.mock.method(globalThis,'fetch',async()=>{throw Error('unexpected')})
  for(const url of ['http://pull-price.com/cards/a/b/c','https://pull-price.com@other.test/cards/a/b/c',
      'https://pull-price.com.example.org/cards/a/b/c',urls[0]+'/',urls[0]+'?test',urls[0]+'/..',
      urls[1].replace('mew-23237','%2e%2e'),urls[1]+'\\x',urls[1]+'\n',urls[1]+'?'+ 'x'.repeat(2049)]){
    await assert.rejects(cardLinks([urls[0],url]))
  }
  for(const inputs of [[],[...urls,urls[0]]])await assert.rejects(cardLinks(inputs))
  assert.equal(mock.mock.callCount(),0)
})
test('strip query parameters and preserve both exact identities for one market batch',async t=>{
  const calls=[]
  t.mock.method(globalThis,'fetch',async(url,opts)=>{
    calls.push(url)
    assert.equal(opts.redirect,'error')
    if(urls.includes(url)){
      assert.equal(opts.credentials,'omit')
      assert.equal(new Headers(opts.headers).has('authorization'),false)
      return html(markup(product(urls.indexOf(url))))
    }
    assert.equal(url,'https://api.pull-price.com/v1/quotes?market_only=true&max_age_days=7&tcgplayer_ids=565454,516654')
    assert.equal(opts.headers.Authorization,'Bearer fixture')
    return Response.json({marketOnly:true,maxAgeDays:7,currency:'USD',source:'tcgcsv_tcgplayer',quoted:2,total:2,missing:[],
      data:products.map((tcgplayerProductId,i)=>({id:ids[i],tcgplayerProductId,game:'pokemon',printing:'Holofoil',status:'quoted',
        basis:'market',price:i?0.28:4.92,sourcePrice:i?0.28:4.92,asOf:new Date().toISOString().slice(0,10)})).reverse()})
  })
  const result=await cardLinks(urls.map(url=>url+'/?private=secret#section'))
  assert.deepEqual(calls,urls)
  assert.equal(result.comparisonPreview,'https://api.pull-price.com/try?via=github&product=565454&compare=516654')
  assert.ok(!JSON.stringify(result).includes('secret'))
  const batch=await valueInventory(inventoryRows(result),{key:'fixture'})
  assert.deepEqual(batch.data.map(r=>r.unitCents),[492,28])
  assert.equal(calls.length,3)
})
test('do not transfer a related quote or infer a missing finish',async t=>{
  const p=product(0)
  p.isRelatedTo=product(1)
  t.mock.method(globalThis,'fetch',async()=>html(markup(p)))
  const related=await cardLinks([urls[0]])
  assert.equal(related.cards[0].productId,565454)
  assert.equal(related.cards[0].preview,null)
  assert.throws(()=>inventoryRows(related))
  delete p.isRelatedTo
  p.additionalProperty.pop()
  const absent=await cardLinks([urls[0]])
  assert.equal(absent.cards[0].printing,null)
  assert.throws(()=>inventoryRows(absent))
})
test('reject nonmatching, duplicate, malformed or oversized pages',async t=>{
  let response
  t.mock.method(globalThis,'fetch',async()=>response)
  const p=product(0)
  for(const body of [markup(product(1)),markup(p)+markup(p),markup({...p,identifier:[]}),
      markup({...p,identifier:[...p.identifier,p.identifier[0]]}),markup({...p,'@id':'other'}),
      markup(p)+' '.repeat(1024*1024)]){
    response=html(body)
    await assert.rejects(cardLinks([urls[0]]))
  }
  for(response of [new Response(markup(p)),new Response(null,{status:302}),new Response(null,{status:404})])
    await assert.rejects(cardLinks([urls[0]]))
})

test('distinct links cannot silently double-count the same product or card',async t=>{
  const pair=urls.map((_,i)=>product(i))
  t.mock.method(globalThis,'fetch',async url=>html(markup(pair[urls.indexOf(url)])))
  for(const i of [0,1]){
    pair[1]=product(1)
    pair[1].identifier[i]=pair[0].identifier[i]
    await assert.rejects(cardLinks(urls))
  }
})

test('two page reads overlap and reverse completion preserves order',async t=>{
  const pending=[]
  t.mock.method(globalThis,'fetch',url=>new Promise(resolve=>{
    pending.push(()=>resolve(html(markup(product(urls.indexOf(url))))))
  }))
  const pair=cardLinks(urls)
  assert.equal(pending.length,2)
  pending[1]()
  pending[0]()
  assert.deepEqual((await pair).cards.map(c=>c.productId),products)
})

test('an invalid page cancels the other read without a partial result',async t=>{
  let cancelled=false
  t.mock.method(globalThis,'fetch',(url,{signal})=>url===urls[1]?html(markup(product(0))):
    new Promise((_,reject)=>signal.addEventListener('abort',()=>{
      cancelled=true
      reject(Error('cancelled'))
    },{once:true})))
  await assert.rejects(cardLinks(urls),/unique card identity/)
  assert.equal(cancelled,true)
})

test('ten pages stay ordered with two outstanding reads and validate the last link before starting',async t=>{
  let active=0, peak=0, count=0
  const list=Array.from({length:10},(_,i)=>'https://pull-price.com/cards/onepiece/OP-01/id-'+i)
  t.mock.method(globalThis,'fetch',async url=>{
    const i=list.indexOf(url)
    assert.ok(i>=0)
    count++
    peak=Math.max(peak,++active)
    await new Promise(resolve=>setTimeout(resolve,i===0?15:1))
    active--
    return html(markup({...product(0),url,'@id':url+'#card',
      identifier:[prop('TCGplayer product ID',String(100+i)),prop('PullPrice card ID',ids[0].slice(0,-1)+i)]}))
  })
  for(const values of [[...list,list[0]+'x'],[...list.slice(1),'https://other.example/'],[...list.slice(1),list[9]+'?private']])
    await assert.rejects(cardLinks(values))
  assert.equal(count,0)
  const result=await cardLinks(list.map(s=>s+'?secret'))
  assert.equal(peak,2)
  assert.equal(count,10)
  assert.equal(result.comparisonPreview,undefined)
  assert.deepEqual(result.cards.map(c=>c.url),list)
})

test('only explicit current page market properties count, including grouped USD amounts',async()=>{
  const {pageMarket}=await import('./card-link.mjs')
  const p=prop('TCGplayer market price on 2026-12-24','$1,234.56')
  const check=rows=>pageMarket(rows,urls[0],'2026-12-31')
  assert.equal(check([p]).marketUsdCents,123456)
  for(const rows of [[p,p],[],[p,prop('Quote freshness','Older')],[p,prop('Current price status','Unknown')],
    [prop('TCGplayer low listing (ask) on 2026-12-31','$2.99')],[prop('TCGplayer market price on 2026-12-23','$2.99')],
    [prop('TCGplayer market price on 2027-01-01','$2.99')],[prop('TCGplayer market price on 2026-12-32','$2.99')],
    [p,prop('TCGplayer price on 2026-12-31','$2.99')],[{...p,'@type':'Offer'}],
    ...['$0.00','$1,23.00','€4.00','$1.1','$01.23','$-3.99','$100.00 USD'].map(value=>[{...p,value}])])
    assert.equal(check(rows).marketUsdCents,null)
})

test('only report dated euro trends on request and never fill a US market price',async t=>{
  const url='https://pull-price.com/cards/magic/sld-2576/plains-godzilla-lands-63'
  const p={...product(0),url,'@id':url+'#card',additionalProperty:[
    prop('Set','Secret Lair'),prop('Cardmarket product ID','464464'),
    prop('Cardmarket trend (EUR) on 2026-01-01','€11.27'),prop('Cardmarket reference scope','Japanese foil')]}
  const source=markup(p)+'<b>Cardmarket trend · €11.27 · Japanese foil</b>European guide for product #464464 on 2026-01-01.'
  let body=source
  t.mock.method(globalThis,'fetch',async()=>html(body))
  const lookup=async(opts={includeRegional:true,includeMarket:true})=>(await cardLinks([url],opts)).cards[0]
  assert.equal('regional' in await lookup({}),false)
  const {regional,market}=await lookup()
  assert.equal(market.marketUsdCents,null)
  assert.equal(regional.source,url)
  assert.equal(regional.cents,1127)
  assert.equal(regional.scope,'Japanese foil')
  assert.equal(regional.productId,464464)
  assert.equal(regional.currency,'EUR')
  for(const bad of [source.replace('€11.27','€11.28'),source.replaceAll('€11.27','€0.00'),source.replace('464464','2'),
    source.replaceAll('2026-01-01','2026-02-30'),source.replaceAll('2026-01-01','2999-01-01'),
    source.replace('Japanese foil','Product trend'),source.replace('€11.27','$11.27'),
    source.replace('"additionalProperty":[','"additionalProperty":['+JSON.stringify(p.additionalProperty[1])+','),
    ...['isRelatedTo','offers'].map(k=>source.replace('"additionalProperty":','"'+k+'":{},"additionalProperty":'))]){
    body=bad
    assert.equal((await lookup()).regional,null)
  }
})
