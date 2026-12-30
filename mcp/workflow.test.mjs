import test from 'node:test'
import assert from 'node:assert/strict'
import {run} from './workflow.mjs'

const card = {id:'selected', game:'flesh-blood-tcg', set:{code:'mst-23476',name:'Part the Mistveil'},
  collectorNumber:'MST001', tcgplayerProductId:551458}
const search = {data:[{...card,id:'other'},card]}
const row = {...card, setCode:card.set.code, status:'quoted', price:1}
function mock(data) {
  return async (name, args) => {
    if (name === 'searchCards') {
      assert.equal(args.collector_number,'MST001')
      return search
    }
    assert.equal(name,'getCurrentQuotes')
    assert.deepEqual(args,{tcgplayer_ids:[551458], max_age_days:7})
    assert.ok(data)
    return {data, currency:'USD', source:'fixture'}
  }
}
test('only search until a valid ID is supplied', async () => {
  assert.equal(await run(mock(),['nuu']),search)
  await assert.rejects(run(mock(),['nuu','unknown']),/listed card/)
  await assert.rejects(run(mock(),['unknown']),/Invalid selection/)
})
test('preserve source and currency for an exact match', async () => {
  const result = await run(mock([row]),['nuu','selected'])
  assert.equal(result.quote,row)
  assert.equal(result.currency,'USD')
  assert.equal(result.source,'fixture')
})
test('withhold missing, stale or mismatched quotes including shared product IDs', async () => {
  for (const data of [[],[{...row,status:'stale'}],[{...row,id:'other'}],
    [{...row,setCode:'other'}],[{...row,collectorNumber:'001'}]]) {
    const result = await run(mock(data),['nuu','selected'])
    assert.equal(result.price,null)
    assert.ok(!result.quote)
  }
})

function historyMock(data, days, view) {
  return async (name, args) => {
    if (name === 'searchCards') return search
    assert.equal(name,'getBatchHistory')
    assert.deepEqual(args,{tcgplayer_ids:[551458], days:90, view})
    return {data:data.map(item=>({setName:card.set.name,...item})), requestedDays:90, days, windowLimited:days<90,
      mayIncludeListings:true, observedOnly:true, currency:'USD', view}
  }
}
test('a limited window preserves the returned days and empty summary', async () => {
  const result = await run(historyMock([{...card,summary:{observedCount:0}}],30,'summary'),
    ['nuu','selected','90'])
  assert.equal(result.days,30)
  assert.equal(result.windowLimited,true)
  assert.equal(result.status,'no_observations')
  assert.equal(result.mayIncludeListings,true)
})
test('dated observations preserve gaps', async () => {
  const observations = [{date:'2026-12-01',avg:1},{date:'2026-12-05',avg:2}]
  const result = await run(historyMock([{...card,observations}],90,'observations'),
    ['nuu','selected','90','observations'])
  assert.equal(result.status,'observed')
  assert.equal(result.windowLimited,false)
  assert.deepEqual(result.history.observations,observations)
})
test('missing and mismatched histories cannot leak observations', async () => {
  for (const data of [[],[{...card,id:'other'}],[{...card,setName:'other'}]]) {
    const result = await run(historyMock(data,90,'summary'),['nuu','selected','90'])
    assert.equal(result.history,null)
    assert.equal(result.status,data.length ? 'printing_mismatch' : 'missing')
  }
})
test('invalid windows and modes spend no requests', async () => {
  for (const args of [['91'],['30','chart'],['30','summary','more']]) {
    await assert.rejects(run(()=>assert.fail(),['nuu','selected',...args]),/Invalid selection/)
  }
})

test('custom estimate compares every plan and returns null if none fits', async () => {
  for (const fits of [true,false]) {
    const result = await run(async (tool,input)=>{
      assert.equal(tool,'estimateBatchHistory')
      assert.deepEqual(input,{products:50,refreshes:15,days:60})
      return {recommended:fits?'fixture':null,plans:[
        {id:'fixture',name:'Fixture',priceCents:123,monthlyCalls:90,monthlyLimit:100,historyDays:fits?90:30,fits}
      ]}
    },['estimate','50','15','60'])
    assert.equal(result.monthlyUSD,fits?1.23:null)
    assert.equal(result.plan,fits?'Fixture':null)
    assert.equal(result.plans[0].fits,fits)
  }
})

const userSearch = ['search','Nuu','--game','flesh-blood-tcg','--set','mst-23476','--number','MST001']
test('custom filters preserve leading zeros and never automatically choose a candidate', async () => {
  const out = await run(async (name,input)=>{
    assert.equal(name,'searchCards')
    assert.deepEqual(input,{q:'Cloud',game:'magic',collector_number:'001',page:2})
    return search
  },['search','Cloud','--game','magic','--number','001','--page','2'])
  assert.equal(out,search)
})
test('custom quote and history repeat the search and enforce the same confirmation', async () => {
  const confirmed = [...userSearch,'--id','selected']
  assert.equal((await run(mock([row]),confirmed)).quote,row)
  await assert.rejects(run(mock(),[...userSearch,'--id','removed']),/listed card/)
  const mismatch = await run(historyMock([{...card,id:'other'}],30,'observations'),
    [...confirmed,'--days','90','--view','observations'])
  assert.equal(mismatch.status,'printing_mismatch')
  assert.equal(mismatch.history,null)
})
test('reject invalid workload, missing confirmation and conflicting filters before requests', async () => {
  let calls=0
  for (const args of [['estimate','1','1'],['estimate','0','1','30'],['estimate','1','745','1'],
    ['estimate','1000001','1','1'],['estimate','1','1','91'],['estimate','1.5','1','1'],
    ['search','Cloud'],[...userSearch,'--days','30'],[...userSearch,'--view','summary'],
    [...userSearch,'--page','21'],[...userSearch,'--game','magic'],[...userSearch,'--bad','x']]) {
    await assert.rejects(run(()=>{calls++},args))
  }
  assert.equal(calls,0)
})

const a = 'b1b6bda2-caae-44bb-82c8-36b77d75905f'
const b = '68c81f5d-d6ae-465b-930a-6d7f7bc9baf2'
const pins = ['watch','517045:'+a,'551458:'+b]
const first = {tcgplayerProductId:517045,id:a,status:'quoted',price:42,asOf:'2026-12-28'}
const second = {tcgplayerProductId:551458,id:b,status:'stale',price:null}
test('watch refreshes two confirmed printings in one call, preserving requested order',async()=>{
  const calls=[]
  const result=await run(async (...args)=>{
    calls.push(args)
    return {source:'fixture',currency:'USD',data:[second,first],missing:[]}
  },pins)
  assert.deepEqual(calls,[['getCurrentQuotes',{tcgplayer_ids:[517045,551458],max_age_days:7}]])
  assert.deepEqual(result,{source:'fixture',currency:'USD',valuation:{requested:2,priced:1,excluded:1,coverage:'partial',subtotalUsdCents:4200},data:[first,second]})
})
test('watch withholds a different printing and keeps missing products explicit',async()=>{
  const out=await run(async()=>({data:[{...first,id:b}],missing:[551458]}),pins)
  assert.deepEqual(out.data,[
    {id:a,tcgplayerProductId:517045,status:'printing_mismatch',price:null},
    {id:b,tcgplayerProductId:551458,status:'missing',price:null}
  ])
})
test('watch reports capped windows, no observations and mismatched summaries',async()=>{
  const response=await run(async(name,params)=>{
    assert.equal(name,'getBatchHistory')
    assert.deepEqual(params,{tcgplayer_ids:[517045,551458],days:90,view:'summary'})
    return {days:30,requestedDays:90,windowLimited:true,missing:[],data:[
      {id:a,tcgplayerProductId:517045,summary:{observedCount:0}},
      {id:a,tcgplayerProductId:551458,summary:{observedCount:20}}
    ]}
  },[...pins,'--days','90'])
  assert.equal(response.windowLimited,true)
  assert.equal(response.days,30)
  assert.equal(response.data[0].status,'no_observations')
  assert.equal(response.data[1].summary,null)
})
test('watch rejects ambiguous or invalid inputs before sending anything',async()=>{
  let calls=0
  for (const args of [['watch'],['watch','1:'+a,'1:'+b],['watch','1:'+a,'2:'+a],
    ['watch','123:bad'],['watch','0:'+a],['watch','1000000000:'+a],
    [...pins,'--days','91'],[...pins,'--days','3','--days','7'],
    ['watch',...Array(101).fill(pins[1])]]) {
    await assert.rejects(run(async()=>{ calls++ },args))
  }
  assert.equal(calls,0)
})
test('watch rejects incomplete or repeated product coverage',async()=>{
  for (const data of [[first],[first,first,second]]) {
    await assert.rejects(run(async()=>({data,missing:[]}),pins),/Unexpected response/)
  }
})
test('watch enforces per-tool batch limits even with distinct pairs',async()=>{
  const entries=Array.from({length:101},(_,i)=>
    (i+1)+':00000000-0000-4000-8000-'+String(i+1).padStart(12,'0'))
  for (const [max,options] of [[100,[]],[50,['--days','1']]]) {
    let calls=0
    const request=async(_,args)=>{
      calls++
      return {data:[],missing:args.tcgplayer_ids}
    }
    const out=await run(request,['watch',...entries.slice(0,max),...options])
    assert.equal(out.data.length,max)
    await assert.rejects(run(request,['watch',...entries.slice(0,max+1),...options]),/Invalid selection/)
    assert.equal(calls,1)
  }
})
test('watch prices one of each in integer cents with a same-day cutoff',async()=>{
  const out=await run(async(name,input)=>{
    assert.equal(name,'getCurrentQuotes')
    assert.equal(input.max_age_days,0)
    return {currency:'USD',missing:[],data:[{...first,price:0.1},{...second,status:'quoted',price:0.2}]}
  },[...pins,'--max-age-days','0'])
  assert.deepEqual(out.valuation,{requested:2,priced:2,excluded:0,coverage:'complete',subtotalUsdCents:30})
})
test('watch keeps an entirely unavailable subtotal null and history separate',async()=>{
  const missing=async()=>({data:[],missing:[517045,551458]})
  const mixed=async()=>({currency:'USD',data:[{...first,id:b},second],missing:[]})
  for (const request of [missing,mixed]) {
    assert.deepEqual((await run(request,pins)).valuation,
      {requested:2,priced:0,excluded:2,coverage:'unpriced',subtotalUsdCents:null})
  }
  assert.ok(!('valuation' in await run(missing,[...pins,'--days','7'])))
})
test('watch refuses unsupported cutoffs and conflicting options before calling',async()=>{
  let calls=0
  for(const flags of [['8'],['-1'],['01'],['0','--days','1'],['1','--max-age-days','2']]){
    await assert.rejects(run(async()=>{calls++},[...pins,'--max-age-days',...flags]))
  }
  assert.equal(calls,0)
})
test('watch rejects ambiguous currency, sub-cent or unsafe quotes',async()=>{
  for(const [currency,price] of [['EUR',1],['USD',0.123],['USD',null],['USD',1e16],['USD',0]]){
    await assert.rejects(run(async()=>({currency,data:[{...first,price},second],missing:[]}),pins),/Unexpected response/)
  }
})
test('one watch returns dated averages in confirmed order and hides mismatches',async()=>{
  const observations=[{date:'2026-12-02',avg:4}]
  let calls=0
  const args=[...pins,'--days','14','--view','observations']
  const result=await run(async(name,input)=>{
    calls++
    assert.equal(name,'getBatchHistory')
    assert.deepEqual(input,{tcgplayer_ids:[517045,551458],days:14,view:'observations'})
    return {missing:[],data:[{id:a,tcgplayerProductId:551458,observations},{id:a,tcgplayerProductId:517045,observations}]}
  },args)
  assert.equal(calls,1)
  assert.deepEqual(result.data.map(r=>[r.status,r.observations]),[['observed',observations],['printing_mismatch',null]])
  const sparse=await run(async()=>({missing:[517045],data:[{id:b,tcgplayerProductId:551458,observations:[]}]}),args)
  assert.deepEqual(sparse.data.map(r=>[r.status,r.observations]),[['missing',null],['no_observations',[]]])
})
test('watch requires a single history view with a window',async()=>{
  let calls=0
  for(const bad of [['--view','summary'],['--days','2','--view','other'],['--days','1','--view','summary','--view','summary'],['--days','4','--max-age-days','0']])
    await assert.rejects(run(async()=>{calls++},[...pins,...bad]))
  assert.equal(calls,0)
})
test('both confirmation paths support short windows',async()=>{
  for(const args of [['nuu','selected','7'],[...userSearch,'--id','selected','--days','7']]){
    const out=await run(async(name,input)=>{
      if(name==='searchCards')return search
      assert.deepEqual(input,{tcgplayer_ids:[551458],days:7,view:'summary'})
      return {data:[{...card,setName:card.set.name,summary:{observedCount:1}}]}
    },args)
    assert.equal(out.status,'observed')
  }
})

test('split a final starred collector token without changing case or padding',async()=>{
  for(const number of ['181*/167','001*/005','BFA-076/*','RDE-060/J*','UE17BT/SLG-1-AP01*']){
    const result=await run(async(name,args)=>{
      assert.equal(name,'searchCards')
      assert.deepEqual(args,{q:'Card Name',collector_number:number,game:'game',set:'set'})
      return search
    },['search','Card Name #'+number,'--game','game','--set','set'])
    assert.equal(result,search)
  }
})
test('ambiguous stars and conflicting numbers stay local',async()=>{
  let calls=0
  for(const q of ['Yone *','Yo #1*','Yone #1* #2','Yone #1**','Yone #1*//2','Yone #www.2*','Yone #181*/167 more','Yone #1*'+'0'.repeat(49),'Yone #1*']){
    await assert.rejects(run(async()=>{calls++},['search',q,'--game','game',...(q==='Yone #1*'?['--number','2']:[])]),/Invalid starred/)
  }
  assert.equal(calls,0)
})

const lock=(pair,finish)=>pair+':f-'+Buffer.from(finish).toString('base64url')
const locked=['watch',lock(pins[1],'Holofoil'),lock(pins[2],'Cold Foil')]
test('same UUID with a changed or unknown finish never contributes to the subtotal',async()=>{
  for(const printing of ['Normal',null,undefined,'holofoil']){
    const out=await run(async()=>({currency:'USD',missing:[],data:[
      {...second,printing:'Cold Foil',status:'quoted',price:1.25},
      {...first,printing}
    ]}),locked)
    assert.deepEqual(out.data[0],{tcgplayerProductId:517045,id:a,status:'finish_mismatch',
      expectedPrinting:'Holofoil',price:null})
    assert.equal(out.valuation.subtotalUsdCents,125)
    assert.equal(out.valuation.coverage,'partial')
  }
})
test('finish changes suppress both types of history while preserving other products',async()=>{
  for(const view of ['observations','summary']){
    const detail=view==='summary'?{observedCount:1}:[{avg:20}]
    const out=await run(async()=>({missing:[],data:[
      {...first,printing:'Holofoil',[view]:detail},
      {...second,printing:'Foil',[view]:detail}
    ]}),[...locked,'--days','30','--view',view])
    assert.equal(out.data[0].status,'observed')
    assert.deepEqual(out.data[0][view],detail)
    assert.deepEqual(out.data[1],{id:b,tcgplayerProductId:551458,expectedPrinting:'Cold Foil',
      status:'finish_mismatch',[view]:null})
  }
})
test('bad and incomplete finish tokens fail before a request',async()=>{
  for(const pair of [pins[2],pins[2]+':f-',pins[2]+':f-!!',pins[2]+':f-AB',pins[2]+':f-_w',
      lock(pins[2],' Foil'),lock(pins[2],'A\nB'),lock(pins[2],'a'.repeat(257))]){
    await assert.rejects(run(assert.fail,['watch',locked[1],pair]),/Invalid selection/)
  }
})

test('exact mode keeps a printed star and page without making a choice by rank',async()=>{
 const cmd=['exact','Goro*','--game',card.game,'--page','2','--number','MST001']
 const call=async(name,input)=>{
   assert.equal(name,'searchCards')
   assert.deepEqual(input,{exact_name:'Goro*',game:card.game,page:2,collector_number:'MST001'})
   return {data:[{...card,name:'Goro*'}]}
 }
 assert.equal((await run(call,cmd)).data[0].id,card.id)
 await assert.rejects(run(async()=>({data:[{...card,name:'Goro'}]}),[...cmd,'--id',card.id]),/Unconfirmed/)
})

test('exact mode preserves catalog punctuation and rejects credentials before searching',async()=>{
 for(const title of ['Pikari @Ignister','Madoka//Dub','Island Bearer Francis','_____','______','MM:\\Copy','Cloud…','Yami_Makina']){
  await run(async(_,args)=>{
    assert.equal(args.exact_name,title)
    return {data:[]}
  },['exact',title,'--game','magic'])
 }
 for(const value of ['user@ignister.com','//example.org','some pp_live_abc','Bearer secret','Authorization: Bearer abc123456789']){
  await assert.rejects(run(assert.fail,['exact',value,'--game','magic']),/Invalid title/)
 }
})
