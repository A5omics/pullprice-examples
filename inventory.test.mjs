import test from 'node:test'
import assert from 'node:assert/strict'
import {valueInventory} from './inventory.mjs'

const key='local-test'
const id='12345678-aaaa-bbbb-cccc-123456789abc'
const item={productId:1,game:'magic',quantity:2,printing:'Normal',cardId:id}
const day=n=>new Date(Date.now()-86400000*n).toISOString().slice(0,10)
const quote=(pid,patch={})=>({id,tcgplayerProductId:pid,game:'magic',printing:'Normal',
  status:'quoted',price:0.29,sourcePrice:0.29,basis:'market',asOf:day(1),...patch})
const batch=(data,missing=[],patch={})=>Response.json({marketOnly:true,currency:'USD',
  source:'tcgcsv_tcgplayer',maxAgeDays:7,total:data.length,
  quoted:data.filter(q=>q.status==='quoted').length,data,missing,...patch})

test('deduplicates across finishes and keeps quantities, UUIDs and other local fields private',async t=>{
 const calls=t.mock.method(globalThis,'fetch',async(url,options)=>{
   assert.equal(url,'https://api.pull-price.com/v1/quotes?market_only=true&max_age_days=7&tcgplayer_ids=1,2,3')
   assert.equal(options.redirect,'error')
   assert.equal(options.headers.Authorization,'Bearer '+key)
   return batch([quote(3,{status:'not_market',price:null,basis:'low_ask'}),quote(1)],[2])
 })
 const rows=[item,{...item,quantity:1},{...item,productId:2},{...item,productId:3},
   {...item,printing:'Foil'},{...item,game:'pokemon'},{...item,cardId:id.replace('aaaa','cccc')}]
 const r=await valueInventory(rows,{key})
 assert.equal(calls.mock.callCount(),1)
 assert.deepEqual(r.data.map(q=>q.status),['quoted','quoted','unknown_product','not_market',
  'printing_mismatch','game_mismatch','card_mismatch'])
 assert.deepEqual(r.data.map(q=>q.lineCents),[58,29,null,null,null,null,null])
 assert.equal(r.subtotalCents,87)
 assert.equal(r.quotedCopies,3)
 assert.equal(r.excludedCopies,10)
 assert.equal(r.complete,false)
})

test('rechecks the cutoff on receipt and excludes future and invalid dates',async t=>{
 const dates=[day(7),day(8),day(-1),'2026-02-29',null]
 t.mock.method(globalThis,'fetch',async()=>batch(dates.map((asOf,i)=>quote(i+1,{asOf}))))
 const r=await valueInventory(dates.map((_,i)=>({...item,productId:i+1})),{key})
 assert.deepEqual(r.data.map(q=>q.status),['quoted','too_old','invalid_date','invalid_date','invalid_date'])
 assert.equal(r.subtotalCents,58)
})

test('zero-day policy, empty coverage and references never create a zero valuation',async t=>{
 t.mock.method(globalThis,'fetch',async url=>{
  assert.match(url,/max_age_days=0&/)
  return batch([quote(1),quote(2,{status:'reference_only',price:null,referenceQuote:{price:100}})],[],{maxAgeDays:0})
 })
 const r=await valueInventory([item,{...item,productId:2}],{maxAgeDays:0,key})
 assert.equal(r.subtotalCents,null)
 assert.equal(r.quotedCopies,0)
 assert.equal(r.excludedCopies,4)
})

test('101 products produce two calls and a failed second batch never returns a partial result',async t=>{
 const rows=Array.from({length:101},(_,i)=>({...item,productId:i+1}))
 const calls=[]
 let fail=false
 t.mock.method(globalThis,'fetch',async url=>{
   const ids=new URL(url).searchParams.get('tcgplayer_ids').split(',').map(Number)
   calls.push(ids.length)
   if(fail && ids.length===1)return new Response(null,{status:429})
   return batch(ids.map(pid=>quote(pid)))
 })
 const result=await valueInventory(rows,{key})
 assert.ok(result.complete)
 assert.equal(result.subtotalCents,101*58)
 fail=true
 await assert.rejects(valueInventory(rows,{key}),/429/)
 assert.deepEqual(calls,[100,1,100,1])
})

test('reject invalid local data before network access',async t=>{
 const call=t.mock.method(globalThis,'fetch',async()=>batch([]))
 for(const patch of [{quantity:undefined},{quantity:0},{quantity:1.2},{quantity:1000001},{game:''},{printing:null},
  {productId:0},{cardId:'bad'}]) await assert.rejects(valueInventory([item,{...item,...patch}],{key}))
 await assert.rejects(valueInventory([item],{key,maxAgeDays:8}))
 assert.equal(call.mock.callCount(),0)
})

test('mismatched responses, unsafe cents and corrupted batches fail closed',async t=>{
 let response
 t.mock.method(globalThis,'fetch',async()=>response)
 for(response of [batch([]),batch([quote(1),quote(1)]),batch([quote(2)]),
   batch([quote(1)],[1]),batch([quote(1)],[],{currency:'EUR'}),batch([quote(1)],[],{marketOnly:false}),
   batch([quote(1,{basis:'low_ask'})]),batch([quote(1,{sourcePrice:1})]),
   batch([quote(1,{price:1.011,sourcePrice:1.011})]),batch([quote(1,{status:'too_old'})]),
   batch([quote(1,{price:1e10,sourcePrice:1e10})])]){
   await assert.rejects(valueInventory([{...item,quantity:1000000}],{key}))
 }
})
