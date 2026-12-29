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
