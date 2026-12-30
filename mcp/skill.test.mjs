import test from 'node:test'
import assert from 'node:assert/strict'
import {execute} from '../skills/pullprice/scripts/pullprice.mjs'
const id='68c81f5d-d6ae-465b-930a-6d7f7bc9baf2'
const pin='551458:'+id
const key='fake-secret'
function mock(t,request) {
  const prev=process.env.PULLPRICE_KEY
  process.env.PULLPRICE_KEY=key
  t.after(()=>{if(prev===undefined) delete process.env.PULLPRICE_KEY; else process.env.PULLPRICE_KEY=prev})
  return t.mock.method(globalThis,'fetch',async (url,options)=>{
    assert.equal(new URL(url).origin,'https://api.pull-price.com')
    assert.equal(options.redirect,'error')
    assert.equal(url.includes(key),false)
    return request(new URL(url),options.headers)
  })
}
test('estimate does not send a configured key',async t=>{
  mock(t,(url,headers)=>{
    assert.equal(headers.Authorization,undefined)
    assert.equal(url.pathname,'/v1/estimate')
    return Response.json({currency:'USD',input:{products:10,refreshes:30,days:90},plans:[{id:'test',name:'Test',fits:true,monthlyCalls:60,priceCents:799}],recommended:'test'})
  })
  assert.equal((await execute(['estimate','10','30','90'])).monthlyCalls,60)
})
test('reject credentials, URL queries and duplicate IDs before network',async t=>{
  const fetch=mock(t,()=>assert.fail())
  for (const q of [key,'https://example.org','pp_live_test']) await assert.rejects(execute(['search',q,'--game','magic']))
  await assert.rejects(execute(['watch',pin,pin]))
  assert.equal(fetch.mock.callCount(),0)
})
test('respects a rate limit without retries',async t=>{
  const fetch=mock(t,()=>new Response(null,{status:429,headers:{'Retry-After':'17'}}))
  await assert.rejects(execute(['watch',pin]),/Wait 17 seconds/)
  assert.equal(fetch.mock.callCount(),1)
})
test('exclude carried days and nulls from capped windows',async t=>{
  const day=i=>new Date(Date.now()-i*86400000).toISOString().slice(0,10)
  const history=[{date:day(0),observed:false,avg:2},{date:day(1),observed:true,avg:null}]
  mock(t,(url,headers)=>{
    assert.equal(headers.Authorization,'Bearer '+key)
    return Response.json({currency:'USD',source:'tcgcsv_tcgplayer',missing:[],lane:'raw',days:30,data:[{id,tcgplayerProductId:551458,history}]})
  })
  for (let n=0;n<=2;n++){
    const result=await execute(['watch',pin,'--days','90'])
    assert.equal(result.windowLimited,true)
    assert.deepEqual(result.data[0].coverage,{observedDays:n,daysWithoutObservedAverage:30-n,comparison:n<2?'insufficient_observations':'partial_window'})
    history.push({date:day(2+n),observed:true,avg:1})
  }
})
test('same-day watch forwards zero and never counts a stale quote',async t=>{
  const row={id,tcgplayerProductId:551458,status:'stale',price:null,asOf:new Date(Date.now()-86400000).toISOString().slice(0,10)}
  mock(t,url=>{
    assert.equal(url.searchParams.get('max_age_days'),'0')
    return Response.json({currency:'USD',source:'tcgcsv_tcgplayer',marketOnly:true,maxAgeDays:0,missing:[],data:[row]})
  })
  const args=['watch',pin,'--max-age-days','0']
  assert.equal((await execute(args)).valuation.subtotalUsdCents,null)
  Object.assign(row,{status:'quoted',basis:'market',price:1.23})
  await assert.rejects(execute(args),/could not verify/)
  row.asOf=new Date().toISOString().slice(0,10)
  assert.equal((await execute(args)).valuation.subtotalUsdCents,123)
})
test('chart coverage uses observed averages and preserves gaps',async t=>{
  const day=i=>new Date(Date.now()-i*86400000).toISOString().slice(0,10)
  const history=[{date:day(0),observed:true,avg:3},{date:day(1),observed:false,avg:2},{date:day(2),observed:true,avg:2}]
  const fetch=mock(t,()=>Response.json({currency:'USD',source:'tcgcsv_tcgplayer',missing:[],lane:'raw',days:7,data:[{id,tcgplayerProductId:551458,history}]}))
  const out=await execute(['watch',pin,'--days','7','--view','observations'])
  assert.equal(fetch.mock.callCount(),1)
  assert.deepEqual(out.data[0].observations,[{date:day(2),avg:2},{date:day(0),avg:3}])
  assert.equal(out.data[0].coverage.observedDays,2)
})
test('missing key keeps only a validated single product and makes no request',async t=>{
  const fetch=mock(t,()=>assert.fail())
  process.env.PULLPRICE_KEY='  '
  await assert.rejects(execute(['watch',pin,'--days','14','--view','observations']),e=>
    e.message.includes('https://api.pull-price.com/agents?product=551458#start-request') &&
    e.message.includes('PULLPRICE_KEY') && !e.message.includes(id))
  delete process.env.PULLPRICE_KEY
  for(const args of [['search','Nuu','--game','flesh-blood-tcg'],['watch',pin,'543928:0c55c913-ca8e-4f1a-a552-fc1a89059cb0']]){
    await assert.rejects(execute(args),e=>e.message.includes('https://api.pull-price.com/signup?via=agents') &&
      !/Nuu|551458|543928|MST001/.test(e.message))
  }
  await assert.rejects(execute(['watch','invalid']),/Invalid selection/)
  assert.equal(fetch.mock.callCount(),0)
})

test('split-title skill sends a literal number then checks the complete title before a quote',async t=>{
 const title='Alice of Light // Alice of Shadow'
 const args=['title',title,'--game','force-of-will','--set','bfa-1781','--number','BFA-076/*']
 const fetch=mock(t,url=>{
   assert.equal(url.pathname,'/v1/search')
   assert.equal(url.searchParams.get('collector_number'),'BFA-076/*')
   assert.equal(url.searchParams.get('q'),'Alice of Light Alice of Shadow')
   const c={id,name:title,game:'force-of-will',gameName:'Force of Will',set:{code:'bfa-1781',name:'Battle'},collectorNumber:'BFA-076/*',rarity:null,tcgplayerProductId:null,url:null}
   return Response.json({page:1,limit:5,total:2,data:[c,{...c,id:'00000000-0000-4000-8000-000000000001',name:title+' (Full Art)'}]})
 })
 const result=await execute(args)
 assert.equal(result.numberFilter,'server')
 assert.equal(result.candidateTotal,2)
 assert.deepEqual(result.data.map(c=>c.id),[id])
 await assert.rejects(execute([...args,'--id','00000000-0000-4000-8000-000000000001']),/Choose a listed/)
 assert.equal(fetch.mock.callCount(),2)
})

test('private text in collector filters never reaches the network',async t=>{
 const fetch=mock(t,()=>assert.fail())
 for(const cmd of ['title','search'])for(const n of ['pp_live_abc','Bearer Secret','https://example.org','A\tB']){
   await assert.rejects(execute([cmd,'Alice','--game','magic','--number',n]))
 }
 assert.equal(fetch.mock.callCount(),0)
})

test('short and split titles use the exact HTTP filter, verify the reply and reject drift',async t=>{
 let drift=false
 const fetch=mock(t,url=>{
   const p=url.searchParams
   assert.equal(p.has('q'),false)
   const name=p.get('exact_name')
   assert.ok(['X','Fire // Ice'].includes(name))
   const card={id,name:name+(drift?' (Foil)':''),game:'magic',gameName:'Magic',set:{code:'dmr-17670',name:'Dominaria Remastered'},collectorNumber:'215',rarity:null,tcgplayerProductId:457193,url:null}
   return Response.json({page:1,limit:5,total:1,data:[card]})
 })
 for(const name of ['X','Fire // Ice']){
   const result=await execute(['exact',name,'--game','magic'])
   assert.equal(result.data[0].name,name)
 }
 drift=true
 await assert.rejects(execute(['exact','X','--game','magic','--id',id]))
 for(const name of ['pp_test_fake','https://example.com','www.example.org','me@example.org','x'.repeat(301)])
   await assert.rejects(execute(['exact',name,'--game','magic']))
 assert.equal(fetch.mock.callCount(),3)
})
test('a saved finish mismatch cannot return a price in the bundled skill',async t=>{
 const card={id,tcgplayerProductId:551458,status:'quoted',basis:'market',price:1.23,printing:'Normal',asOf:new Date().toISOString().slice(0,10)}
 mock(t,()=>Response.json({currency:'USD',source:'tcgcsv_tcgplayer',marketOnly:true,maxAgeDays:7,missing:[],data:[card]}))
 const result=await execute(['watch',pin+':f-'+Buffer.from('Foil').toString('base64url')])
 assert.equal(result.data[0].status,'finish_mismatch')
 assert.equal(result.data[0].price,null)
})
