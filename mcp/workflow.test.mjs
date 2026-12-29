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
