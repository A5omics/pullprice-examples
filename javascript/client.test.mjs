import test from 'node:test'
import assert from 'node:assert/strict'
import {pullprice} from './index.js'
test('bounded server requests preserve missing rows and avoid credentials in links',async t=>{
 const calls=[]
 t.mock.method(globalThis,'fetch',async (url,o)=>{
  calls.push(url)
  assert.equal(o.headers.Authorization,'Bearer pp_test_local')
  assert.equal(o.redirect,'error')
  assert.ok(!url.includes('pp_test'))
  if(calls.length===3)return new Response('private',{status:429,headers:{'retry-after':'8'}})
  return Response.json({data:[{price:null}],missing:[3]})
 })
 const api=pullprice('pp_test_local')
 for(const ids of [[],[1,1],[0],['1'],new Array(2),Array.from({length:101},(_,i)=>i+1)])await assert.rejects(api.quotes(ids))
 assert.throws(()=>api.history([3],{days:91}))
 assert.deepEqual((await api.quotes([1,3])).missing,[3])
 assert.equal((await api.history([1],{days:7})).data[0].price,null)
 assert.match(calls[0],/quotes.*market_only=true&max_age_days=7/)
 assert.match(calls[1],/history.*days=7/)
 await assert.rejects(api.quotes([1]),e=>e.status===429&&e.retryAfter==='8'&&!e.message.includes('private'))
})

test('accepts full paid batches without changing defaults or silently splitting',async t=>{
 const api=pullprice('pp_test_local')
 const ids=Array.from({length:100},(_,i)=>i+1)
 const calls=[]
 t.mock.method(globalThis,'fetch',async url=>{
  const query=new URL(url).searchParams
  calls.push([query.get('tcgplayer_ids').split(',').length,query.get('days')])
  return Response.json({data:[],days:30,missing:[]})
 })
 await api.quotes(ids)
 await api.history(ids.slice(0,2))
 for(const n of [2,10,25,50])assert.equal((await api.history(ids.slice(0,n),{days:90})).days,30)
 await assert.rejects(api.history(ids.slice(0,51)),RangeError)
 for(const days of [0,91,1.1,'30',NaN])assert.throws(()=>api.history([1],{days}),RangeError)
 assert.deepEqual(calls,[[100,null],[2,'30'],[2,'90'],[10,'90'],[25,'90'],[50,'90']])
})
test('reports quota reset without leaking the server body',async t=>{
 const reset='2027-02-01T00:00:00Z'
 t.mock.method(globalThis,'fetch',async()=>new Response('private',{status:429,headers:{'X-Quota-Reset':reset}}))
 await assert.rejects(pullprice('pp_test_local').quotes([1]),e=>e.status===429&&e.retryAfter===null&&e.quotaReset===reset&&!e.message.includes('private'))
})
