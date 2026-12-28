import {test} from 'node:test'
import assert from 'node:assert/strict'
import {createTracker, loadCards} from './tracker.mjs'
const account={plan:{historyBatchSize:2,historyDays:30},usage:{remaining:30}}
const card=price=>({data:[{tcgplayerProductId:7,market:{price},history:[{avg:price}]}]})
test('private conditional reads, changed series and plan checks',async t=>{
  const requests=[]
  const response=[
    Response.json(card(10),{headers:{etag:'W/"old"'}}),
    new Response(null,{status:304,headers:{etag:'W/"old"'}}),
    Response.json(card(11),{headers:{etag:'W/"new"'}}),
    Response.json(card(12)), Response.json(card(13)), Response.json(card(14)),
  ]
  t.mock.method(globalThis,'fetch',async(url,{headers})=>{
    if(url.endsWith('/me')){
      assert.equal(headers['If-None-Match'],undefined)
      return Response.json(account)
    }
    requests.push(headers['If-None-Match'])
    return response.shift()
  })
  const read=createTracker('test')
  const [first]=await read([7])
  first.market.price=0
  assert.equal((await read([7]))[0].market.price,10)
  assert.equal((await read([7]))[0].market.price,11)
  await read([7],2)
  await createTracker('another')([7])
  await loadCards([7],30,'test')
  assert.deepEqual(requests,[undefined,'W/"old"','W/"old"',undefined,undefined,undefined])
})
test('temporary gateway or burst errors can recover, quota and authentication failures stop',async t=>{
  const waits=[]
  t.mock.method(globalThis,'setTimeout',(f,ms)=>{waits.push(ms);f()})
  const queue=[
    new Response(null,{status:503}), new Response(null,{status:429,headers:{'retry-after':'3'}}),
    Response.json(card(4),{headers:{etag:'W/"4"'}}),
    new Response(null,{status:429,headers:{'x-quota-remaining':'0'}}),
    new Response(null,{status:401}),new Response(null,{status:503,headers:{'retry-after':'120'}}),
    ...Array.from({length:3},()=>new Response(null,{status:502})),
  ]
  t.mock.method(globalThis,'fetch',async url=>url.endsWith('/me')?Response.json(account):queue.shift())
  const read=createTracker('test')
  assert.equal((await read([7]))[0].market.price,4)
  assert.ok(waits[0]>=500&&waits[1]>=3000)
  for(const code of [429,401,503,502])await assert.rejects(read([7]),new RegExp('HTTP '+code))
  assert.equal(queue.length,0)
  assert.equal(waits.length,4)
})
test('evicts older history batches and rejects a 304 without matching local data',async t=>{
  let calls=0
  t.mock.method(globalThis,'fetch',async(url,{headers})=>{
    if(url.endsWith('/me'))return Response.json(account)
    assert.equal(headers['If-None-Match'],undefined)
    return ++calls<=17?Response.json({data:[]},{headers:{etag:'"daily"'}}):new Response(null,{status:304})
  })
  const read=createTracker('test')
  for(let id=1;id<=17;id++)await read([id])
  await assert.rejects(read([1]),/HTTP 304/)
})
