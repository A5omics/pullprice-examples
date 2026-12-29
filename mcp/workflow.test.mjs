import test from 'node:test'
import assert from 'node:assert/strict'
import {run} from './workflow.mjs'

const card = {id:'selected', game:'flesh-blood-tcg', set:{code:'mst-23476'},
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
