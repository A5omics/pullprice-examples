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
 for(const ids of [[],[1,1],[0],['1'],new Array(2),[...Array(11).keys()]])await assert.rejects(api.quotes(ids))
 assert.throws(()=>api.history([3],{days:31}))
 assert.deepEqual((await api.quotes([1,3])).missing,[3])
 assert.equal((await api.history([1],{days:7})).data[0].price,null)
 assert.match(calls[0],/quotes.*market_only=true&max_age_days=7/)
 assert.match(calls[1],/history.*days=7/)
 await assert.rejects(api.quotes([1]),e=>e.status===429&&e.retryAfter==='8'&&!e.message.includes('private'))
})
