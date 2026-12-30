import {test} from 'node:test'
import assert from 'node:assert/strict'
import {spawnSync} from 'node:child_process'
import {observedHistory} from './history-report.mjs'

const row=id=>({tcgplayerProductId:id,id:String(id),printing:'Foil',game:'pokemon',name:'sample',
  market:{price:3,currency:'USD'},history:[
    {date:'2026-12-30',avg:7,observed:false},{date:'2026-12-29',avg:null,observed:true},
    {date:'2026-12-28',avg:3,observed:true},{date:'2026-12-27',avg:2,observed:true}]})
const batch=(data,missing=[])=>({currency:'USD',lane:'raw',days:30,data,missing})
function mock(t,replies){
  const old=process.env.PULLPRICE_KEY
  process.env.PULLPRICE_KEY='fixture'
  t.after(()=>{if(old===undefined)delete process.env.PULLPRICE_KEY;else process.env.PULLPRICE_KEY=old})
  const calls=[]
  t.mock.method(globalThis,'fetch',async(url,options)=>{
    assert.equal(options.headers.Authorization,'Bearer fixture')
    assert.equal(options.redirect,'error')
    calls.push(url)
    return Response.json(replies.shift())
  })
  return calls
}
test('four IDs on Free use one plan check and two batches, keeping gaps and identity',async t=>{
  const calls=mock(t,[{plan:{historyBatchSize:2,historyDays:30},usage:{remaining:2}},
    batch([row(630870),row(517045)]),batch([row(516654)],[551458])])
  const result=await observedHistory(['517045','630870','551458','516654'])
  assert.deepEqual(calls,['me','history?tcgplayer_ids=517045,630870&days=30','history?tcgplayer_ids=551458,516654&days=30'].map(x=>'https://api.pull-price.com/v1/'+x))
  assert.deepEqual(result.map(x=>x.tcgplayerProductId),[517045,630870,551458,516654])
  assert.deepEqual(result[0].observations,[{date:'2026-12-27',usd:2},{date:'2026-12-28',usd:3}])
  assert.equal(result[0].printing,'Foil')
  assert.equal(result[2].quoteStatus,'unknown_product')
  assert.deepEqual(result[2].observations,[])
})
test('invalid IDs never reach the API and incomplete replies fail closed',async t=>{
  const calls=mock(t,[batch([row(1)])])
  for(const values of [[],['0'],['-1'],['01'],['1','1'],['https://example.com'],Array.from({length:11},(_,i)=>String(i+1))])
    await assert.rejects(observedHistory(values),/distinct/)
  assert.equal(calls.length,0)
  await assert.rejects(observedHistory(['1','2']),/Unexpected history/)
})
test('CLI without a key gives a setup hint and no JSON',()=>{
  const r=spawnSync(process.execPath,['history-report.mjs','517045'],{cwd:new URL('.',import.meta.url),env:{},encoding:'utf8'})
  assert.equal(r.status,1)
  assert.equal(r.stdout,'')
  assert.match(r.stderr,/Set PULLPRICE_KEY/)
})
