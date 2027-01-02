import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {variants,selectedInventory,comparePrintings} from './one-piece.mjs'
const rows=JSON.parse(readFileSync(new URL('one-piece-2026-12-30.json',import.meta.url)))
test('the OP snapshot retains every number, distinct card and release, including unresolved IDs',()=>{
  const urls=new Set(),cards=new Set(),unique=new Set(),groups=new Map()
  for(const row of rows){
    if(!groups.has(row[0]))groups.set(row[0],[])
    groups.get(row[0]).push(row)
  }
  assert.equal(groups.size,2152)
  let ambiguous=0,shared=0,missing=0
  for(const [number,list] of groups){
    const found=variants(number)
    if(found.matches>1)ambiguous++
    assert.equal(found.matches,list.length)
    for(const [i,c] of found.cards.entries()){
      const [,release,name,slug,uuid,id,status]=list[i]
      assert.deepEqual([c.release,c.name,c.cardId,c.productId,c.idStatus],[release,name,uuid,id,status])
      assert.match(c.cardId,/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/)
      assert.match(c.url,/^https:\/\/pull-price\.com\/cards\/onepiece\/[A-Z0-9_-]{1,64}\/[a-zA-Z0-9_-]{1,300}$/)
      assert.equal(c.url.split('/').at(-1),slug)
      urls.add(c.url)
      cards.add(c.cardId)
      if(status==='unique'){
        assert(Number.isSafeInteger(id)&&id>0)
        unique.add(id)
        assert.equal(c.preview,'https://api.pull-price.com/try?via=github&product='+id)
      }else{
        assert.equal(c.preview,null)
        if(status==='missing'){assert.equal(id,null);missing++}
        else{assert.equal(status,'shared');assert.ok(id);shared++}
      }
    }
  }
  assert.deepEqual([urls.size,cards.size,unique.size,shared,missing,ambiguous],[4141,4141,4009,52,80,851])
  for(const r of rows.filter(r=>r[6]==='shared'))assert(!unique.has(r[5]))
})
test('printed number and release are independent and exact',()=>{
  assert.equal(variants('op05-119').matches,10)
  assert.deepEqual(variants('OP05-119','op-05').cards.map(c=>c.productId),[527024,527026,530122])
  assert.deepEqual(variants('OP01-016','OP-05').cards.map(c=>c.productId),[527035])
  assert.equal(variants('OP01-016','OP-18').matches,0)
  assert.equal(variants('OP99-999').matches,0)
  for(const q of ['OP1-016','OP01-16','OP01-016 ','OP01-016?','OP01/016',null])assert.throws(()=>variants(q))
})
test('invalid, shared, repeated and unrelated IDs cannot start a page read',async t=>{
  let calls=0
  t.mock.method(globalThis,'fetch',async()=>{calls++;throw Error()})
  for(const ids of [[],[527024,527024],[527024,527035],[527024,527026,530122],['527024'],[null]])
    await assert.rejects(selectedInventory('OP05-119',ids))
  for(const r of rows.filter(r=>r[6]!=='unique'))await assert.rejects(selectedInventory(r[0],[r[5]]))
  for(const ids of [[],[527024],[527024,527024],[527024,527035],[527024,527026,530122],['527024',527026]])
    await assert.rejects(comparePrintings('OP05-119',ids))
  await assert.rejects(comparePrintings('OP08-091',[558128,527024]))
  assert.equal(calls,0)
})
test('selection preserves order and rejects changes to card, number, ID and finish',async t=>{
  const pair=variants('OP05-119','OP-05').cards
  const prop=(name,value)=>({'@type':'PropertyValue',name,value})
  let patch={}
  t.mock.method(globalThis,'fetch',async url=>{
    const c=pair.find(x=>x.url===url)
    const data={card:c.cardId,id:c.productId,number:'OP05-119',printing:'Foil',...patch}
    const product={'@type':'Product',name:c.name,url,'@id':url+'#card',
      identifier:[prop('TCGplayer product ID',String(data.id)),prop('PullPrice card ID',data.card)],
      additionalProperty:[prop('Set','Awakening of the New Era'),prop('Collector number',data.number),
        ...(data.printing?[prop('Headline printing',data.printing)]:[])]}
    return new Response('<link rel="canonical" href="'+url+'"><script type="application/ld+json">'+JSON.stringify(product)+'</script>',{headers:{'content-type':'text/html'}})
  })
  const ids=[527026,527024]
  assert.deepEqual(await selectedInventory('OP05-119',ids),[pair[1],pair[0]].map(({cardId,productId})=>({cardId,productId,game:'onepiece',printing:'Foil',quantity:1})))
  for(patch of [{id:527026},{card:pair[1].cardId},{number:'OP05-118'},{printing:null}])
    await assert.rejects(selectedInventory('OP05-119',[527024]))
})

test('price differences use two same-day markets in argument order, never asks or stale quotes',async t=>{
  const cards=variants('OP01-047','OP-01').cards
  const prop=(name,value)=>({'@type':'PropertyValue',name,value})
  const day=n=>new Date(Date.now()-n*86400000).toISOString().slice(0,10)
  let age=1,kind='market price',price='$0.51',wrong=false
  t.mock.method(globalThis,'fetch',async(url,options)=>{
    assert.equal(options.headers.Authorization,undefined)
    const c=cards.find(r=>r.url===url)
    const second=c.productId===454571
    const product={'@type':'Product',name:c.name,url,'@id':url+'#card',
      identifier:[prop('TCGplayer product ID',String(c.productId)),prop('PullPrice card ID',wrong?cards[0].cardId:c.cardId)],
      additionalProperty:[prop('Set','Romance Dawn'),prop('Collector number','OP01-047'),prop('Headline printing','Foil'),
        prop('TCGplayer '+(second?kind:'market price')+' on '+day(second?age:1),second?price:'$31.53')]}
    return new Response('<link rel="canonical" href="'+url+'"><script type="application/ld+json">'+JSON.stringify(product)+'</script>',{headers:{'content-type':'text/html'}})
  })
  const ids=[453515,454571]
  const run=()=>comparePrintings('op01-047',ids)
  const result=await run()
  assert.equal(result.comparisonDate,day(1))
  assert.equal(result.secondMinusFirstUsdCents,-3102)
  assert.equal(result.comparisonPreview,'https://api.pull-price.com/try?via=github&product=453515&compare=454571')
  assert.equal(result.historyPath,'/v1/history?tcgplayer_ids=453515,454571&days=30')
  assert.equal((await comparePrintings('OP01-047',[...ids].reverse())).secondMinusFirstUsdCents,3102)
  price='$31.53'
  assert.equal((await run()).secondMinusFirstUsdCents,0)
  for([age,kind] of [[2,'market price'],[8,'market price'],[-1,'market price'],[1,'low listing (ask)']]){
    const data=await run()
    assert.equal(data.comparisonDate,null)
    assert.equal(data.secondMinusFirstUsdCents,null)
    assert.equal(data.cards[0].market.marketUsdCents,3153)
  }
  wrong=true
  await assert.rejects(run())
})
