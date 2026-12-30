import {test} from 'node:test'
import assert from 'node:assert/strict'
import {createTracker, loadCards} from './tracker.mjs'
const account={plan:{historyBatchSize:2,historyDays:30},usage:{remaining:30}}
const batch=(data,missing=[],days=30)=>({currency:'USD',lane:'raw',days,data,missing})
const row=(id,price=10)=>({tcgplayerProductId:id,market:{price,currency:'USD'},
  history:[{date:'2026-01-02',avg:price,observed:true}]})
const card=(price,days=30)=>batch([row(7,price)],[],days)
test('private conditional reads, changed series and plan checks',async t=>{
  const requests=[]
  const response=[
    Response.json(card(10),{headers:{etag:'W/"old"'}}),
    new Response(null,{status:304,headers:{etag:'W/"old"'}}),
    Response.json(card(11),{headers:{etag:'W/"new"'}}),
    Response.json(card(12,2)), Response.json(card(13)), Response.json(card(14)),
  ]
  t.mock.method(globalThis,'fetch',async(url,{headers})=>{
    assert.ok(!url.endsWith('/me'))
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
    return ++calls<=17?Response.json(batch([],[calls]),{headers:{etag:'"daily"'}}):new Response(null,{status:304})
  })
  const read=createTracker('test')
  for(let id=1;id<=17;id++)await read([id])
  await assert.rejects(read([1]),/HTTP 304/)
})
test('two unique IDs need one request, including when Free clamps the requested 90 days',async t=>{
  const route=t.mock.method(globalThis,'fetch',async url=>{
    assert.ok(url.endsWith('/history?tcgplayer_ids=7,8&days=90'))
    const first=row(7)
    first.history.push({date:'2026-01-01',avg:8,observed:false})
    return Response.json(batch([{...row(8,null),regionalQuote:{currency:'EUR',price:3}},first]))
  })
  const [a,b]=await loadCards([7,'8','7'],90,'test')
  assert.equal(route.mock.callCount(),1)
  assert.deepEqual(a.points.map(p=>[p.usd,p.observed]),[[8,false],[10,true]])
  assert.equal(b.status,'regional_only')
  assert.equal(b.market.price,null)
  assert.equal(b.regionalQuote.currency,'EUR')
})
test('larger collections check quota, apply the plan window and preserve missing IDs',async t=>{
  const calls=[]
  const queue=[{...account,usage:{remaining:1}},account,batch([row(7)],[8]),batch([row(9)])]
  t.mock.method(globalThis,'fetch',async url=>{
    calls.push(url.split('/v1/')[1])
    return Response.json(queue.shift())
  })
  const read=createTracker('test')
  await assert.rejects(read([7,8,9]),/Insufficient/)
  const charts=await read([8,7,9],90)
  assert.equal(charts[0].status,'unknown_product')
  assert.deepEqual(calls,['me','me','history?tcgplayer_ids=8,7&days=30','history?tcgplayer_ids=9&days=30'])
})
test('rejects incomplete, duplicate and malformed series before saving ETags',async t=>{
  const queue=[batch([]),batch([row(8)]),batch([row(7),row(7)]),batch([row(7)],[7]),
    {...card(1),lane:'graded'}, {...card(1),currency:'EUR'},card(-1),
    ...[{date:'2026-02-30'},{observed:1},{avg:'8'}].map(bad=>{
      const data=card(1)
      Object.assign(data.data[0].history[0],bad)
      return data
    })]
  t.mock.method(globalThis,'fetch',async(url,{headers})=>{
    assert.equal(headers['If-None-Match'],undefined)
    return Response.json(queue.shift()??card(1),{headers:{etag:'"tag"'}})
  })
  const read=createTracker('test')
  const count=queue.length
  for(let i=0;i<count;i++) await assert.rejects(read([7]),/Unexpected history/)
  assert.equal((await read([7]))[0].market.price,1)
})
test('retains retail references and the returned window on both fresh and conditional responses',async t=>{
  const retailReference={asOf:'2026-12-26',currency:'USD',basis:'retail',
    prices:[{source:'cardkingdom',finish:'foil',price:3.25}]}
  const doc=batch([{...row(7,null),retailReference}], [8])
  const queue=[Response.json(doc,{headers:{etag:'"ok"'}}),new Response(null,{status:304,headers:{etag:'"ok"'}})]
  t.mock.method(globalThis,'fetch',async()=>queue.shift())
  const read=createTracker('test')
  for(let i=0;i<2;i++){
    const [a,b]=await read([7,8],90)
    assert.deepEqual([a.status,a.market.price,a.points[0].usd],['retail_only',null,null])
    assert.deepEqual(a.retailReference,retailReference)
    a.retailReference.prices[0].price=999
    for(const r of [a,b])assert.deepEqual([r.requestedDays,r.days,r.windowLimited],[90,30,true])
  }
})
test('preserves both retail and regional references and rejects invalid retail data',async t=>{
  const retailReference={asOf:'2026-12-26',currency:'USD',basis:'retail',
    prices:[{source:'manapool',finish:'nonfoil',price:2}]}
  const data={...row(7,null),retailReference,regionalQuote:{currency:'EUR',price:3}}
  t.mock.method(globalThis,'fetch',async()=>Response.json(batch([data])))
  const [a]=await loadCards([7],30,'test')
  assert.equal(a.status,'regional_only')
  assert.equal(a.windowLimited,false)
  assert.deepEqual(a.retailReference,retailReference)
  for(const bad of [{currency:'EUR'},{asOf:'2026-02-31'},{prices:[]},{prices:[{price:1}]},{basis:'market'}]){
    data.retailReference={...retailReference,...bad}
    await assert.rejects(loadCards([7],30,'test'),/Unexpected history/)
  }
})

test('overlapping dashboard reads share work but isolate returned data and revalidate later', async t=>{
  const requests=[]
  t.mock.method(globalThis,'fetch',async(url,{headers})=>{
    requests.push([url,headers['If-None-Match']])
    if (headers['If-None-Match']) return new Response(null,{status:304,headers:{etag:'"first"'}})
    return Response.json(card(10),{headers:{etag:'"first"'}})
  })
  const read=createTracker('key')
  const [a,b,c]=await Promise.all([read([7]),read(['7',7],30),read([7])])
  assert.equal(requests.length,1)
  a[0].points[0].usd=0
  b[0].market.price=0
  assert.equal(c[0].market.price,10)
  assert.equal(b[0].points[0].usd,10)
  const [d,e]=await Promise.all([read([7]),read([7])])
  assert.equal(requests.length,2)
  assert.equal(requests[1][1],'"first"')
  assert.equal(d[0].points[0].usd,10)
  d[0].market.price=3
  assert.equal(e[0].market.price,10)
})

test('only share the same tracker, order and requested days including plan checks',async t=>{
  const paths=[]
  t.mock.method(globalThis,'fetch',async url=>{
    const u=new URL(url)
    paths.push(u.pathname)
    if (u.pathname==='/v1/me') return Response.json(account)
    const ids=u.searchParams.get('tcgplayer_ids').split(',').map(Number)
    return Response.json(batch([],ids,Number(u.searchParams.get('days'))))
  })
  const read=createTracker('one')
  const ids=[7,8,9]
  const a=read(ids,90)
  ids.reverse()
  const [first,second,other,shorter,separate]=await Promise.all([
    a,read(['7',8,9],90),read(ids,90),read([7,8,9],30),createTracker('two')([7,8,9],90)])
  assert.equal(paths.filter(p=>p==='/v1/me').length,4)
  assert.equal(paths.filter(p=>p==='/v1/history').length,8)
  assert.deepEqual(first,second)
  assert.deepEqual(first,separate)
  assert.equal(other[0].tcgplayerProductId,9)
  assert.equal(first[0].tcgplayerProductId,7)
  assert.equal(first[0].windowLimited,true)
  assert.equal(shorter[0].windowLimited,false)
})

test('a shared failed request settles every reader and the next refresh can recover',async t=>{
  let calls=0, fail=true
  t.mock.method(globalThis,'fetch',async()=>{
    calls++
    return fail ? new Response(null,{status:429,headers:{'x-quota-remaining':'0'}}) : Response.json(card(3))
  })
  const read=createTracker('key')
  const results=await Promise.allSettled([read([7]),read([7])])
  assert.ok(results.every(r=>r.status==='rejected'&&/HTTP 429/.test(r.reason.message)))
  assert.equal(calls,1)
  fail=false
  assert.equal((await read([7]))[0].market.price,3)
  assert.equal(calls,2)
})
