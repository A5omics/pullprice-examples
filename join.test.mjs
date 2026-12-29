import {test} from 'node:test'
import assert from 'node:assert/strict'
import {joinHistory,createCatalogJoin} from './join.mjs'

const select = (productId,subTypeName='Normal') => ({productId,subTypeName})
const card = (id,extra={}) => ({
  game:'magic',tcgplayerProductId:id,printing:null,history:[],market:{currency:'USD',price:null},...extra
})
const batch = (data,missing=[]) => Response.json({currency:'USD',lane:'raw',days:30,data,missing},
  {headers:{etag:'"v1"'}})
const retailReference={currency:'USD',basis:'retail',asOf:'2026-12-28',prices:[
  {source:'cardkingdom',finish:'nonfoil',price:0.39},
  {source:'cardkingdom',finish:'foil',price:10.99},
  {source:'manapool',finish:'foil',price:6.50}
]}
const points=[{date:'2026-12-20',avg:4,observed:true}]

test('one request per pair, conditional refresh reapplies finishes without sending local fields',async t=>{
  const calls=[]
  t.mock.method(globalThis,'fetch',async (url,{headers})=>{
    assert.match(url,/\/history\?tcgplayer_ids=2,1&days=90$/)
    assert.ok(!url.includes('private'))
    calls.push(headers['If-None-Match'])
    return calls.length===1?batch([card(1,{retailReference}),card(2,{retailReference})]):
      new Response(null,{status:304,headers:{etag:'"v1"'}})
  })
  const join=createCatalogJoin('test')
  const rows=[{...select(2),comment:'private'},select(1,'Foil'),select(1,'Foil')]
  const first=await join('tcgcsv','magic',rows,90)
  assert.deepEqual(first.map(r=>r.index),[0,1,2])
  assert.deepEqual(first.map(r=>r.retailReference.prices.length),[1,2,2])
  for(const r of first) {
    assert.equal(r.market.price,null)
    assert.equal(r.status,'retail_only')
    assert.deepEqual([r.days,r.requestedDays,r.windowLimited],[30,90,true])
  }
  first[1].retailReference.prices[0].price=999
  assert.equal(first[2].retailReference.prices[0].price,10.99)
  const second=await join('tcgcsv','magic',[select(2,'Foil'),select(1)],90)
  assert.deepEqual(second.map(r=>r.retailReference.prices.map(p=>p.price)),[[10.99,6.5],[0.39]])
  assert.deepEqual(calls,[undefined,'"v1"'])
})
test('history survives a missing current quote only for the right printing',async t=>{
  t.mock.method(globalThis,'fetch',async()=>batch([card(2,{printing:'Foil',history:points})],[3]))
  const rows=await joinHistory('tcgcsv','magic',[select(2,'Foil'),select(2),select(3)],30,'test')
  assert.deepEqual(rows.map(r=>r.status),['no_quote','check_printing','unknown_product'])
  assert.deepEqual(rows.map(r=>r.points.length),[1,0,0])
  assert.equal(rows[2].windowLimited,false)
})
test('no historical quote leaks across products, games or finishes',async t=>{
  const referenceQuote={productId:1,printing:'Normal',price:4}
  t.mock.method(globalThis,'fetch',async()=>batch([card(1,{referenceQuote}),card(2,{referenceQuote})]))
  const rows=[select(1),select(1,'Foil'),select(2)]
  const join=createCatalogJoin('test')
  const r=await join('tcgcsv','magic',rows)
  assert.equal(r[0].referenceQuote.price,4)
  assert.equal(r[0].market.price,null)
  for(const row of r.slice(1)){
    assert.equal(row.status,'check_printing')
    assert.equal(row.referenceQuote,undefined)
  }
  for(const row of await join('tcgcsv','pokemon',rows)){
    assert.equal(row.status,'game_mismatch')
    assert.equal(row.referenceQuote,undefined)
  }
})
test('do not infer an unlabeled EUR trend or use a foil reference for another finish',async t=>{
  const regionalQuote={price:2,currency:'EUR'}
  t.mock.method(globalThis,'fetch',async()=>batch([card(1,{regionalQuote}),
    card(2,{regionalQuote:{...regionalQuote,finish:'foil'}})]))
  const rows=await joinHistory('tcgcsv','magic',[select(1),select(2,'Foil'),select(2,'Holofoil')],30,'test')
  assert.deepEqual(rows.map(r=>r.status),['check_printing','regional_only','check_printing'])
  assert.equal(rows[1].regionalQuote.currency,'EUR')
  assert.equal(rows[1].market.price,null)
})
test('invalid IDs stay local, even when an array stringifies to a numeric ID',async t=>{
  const fetch=t.mock.method(globalThis,'fetch',()=>assert.fail())
  const r=await joinHistory('tcgcsv','magic',[select([1]),select('01'),{},select(null)])
  assert.ok(r.every(x=>x.status==='missing_id'))
  await assert.rejects(joinHistory('lorcast','magic',[]))
  await assert.rejects(joinHistory('tcgcsv','magic',[],0))
  assert.equal(fetch.mock.callCount(),0)
})
test('Lorcast uses headline printing and keeps independent results per input',async t=>{
  t.mock.method(globalThis,'fetch',async()=>batch([card(4,{game:'lorcana-tcg',history:points,
    printing:'Holofoil',market:{price:4,currency:'USD'}})]))
  const [a,b]=await joinHistory('lorcast','lorcana-tcg',[{tcgplayer_id:4},{tcgplayer_id:'4'}],30,'test')
  assert.equal(a.status,'quoted')
  assert.equal(a.printing,'Holofoil')
  a.points[0].usd=999
  assert.equal(b.points[0].usd,4)
})
