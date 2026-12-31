import test from 'node:test'
import assert from 'node:assert/strict'
import {Client} from '@modelcontextprotocol/sdk/client/index.js'
import {InMemoryTransport} from '@modelcontextprotocol/sdk/inMemory.js'
import {publicServer} from './public-server.mjs'
import {report} from './public-report.mjs'
import {batchSelection} from './title-batch.mjs'
import {discover} from './discover.mjs'

const cloud='Cloud, Midgar Mercenary 10 · FINAL FANTASY price history | PullPrice'
const nuu='Nuu, Alluring Desire (Marvel) MST001 · Cold Foil · Part the Mistveil price history | PullPrice'
const normal='Nuu, Alluring Desire MST001 · Normal · Part the Mistveil price | PullPrice'
const link='https://tcgplayer.com/product/517045?private=secret'
async function session(t,patch={}) {
  const calls=[]
  const checkedUTC=new Date().toISOString().slice(0,10)
  const server=publicServer(async()=>{throw Error('no cached match')},async(edition,ids)=>{
    calls.push([edition,ids])
    const products=ids.filter(id=>id!==patch.exclude).map(value=>({
      ...discover({by:'product',value}).candidates[0],
      status:'quoted',asOf:checkedUTC,basis:'market',marketUsdCents:123,
      printing:value==='543928'?'Cold Foil':'Normal',...patch.row
    }))
    return {products,matches:products.length,checkedUTC,source:'https://api.pull-price.com/prices/'+edition+'.csv'}
  })
  const client=new Client({name:'title-batch',version:'1'})
  const [a,b]=InMemoryTransport.createLinkedPair()
  await Promise.all([server.connect(a),client.connect(b)])
  t.after(async()=>{await client.close();await server.close()})
  const run=(values,edition='auto')=>client.callTool({name:'lookupPublicCards',arguments:{edition,values}})
  return {run,calls,client}
}

test('mixed inputs retain order and use only numeric IDs for lookups and history',async t=>{
  const {run,calls}=await session(t)
  const values=[cloud,nuu,link,'551458']
  const data=(await run(values)).structuredContent
  assert.deepEqual(data.products.map(p=>p.tcgplayerProductId),[630870,543928,517045,551458])
  assert.equal(calls.length,3)
  assert.deepEqual(calls.find(([set])=>set==='fab-part-the-mistveil')[1],['543928','551458'])
  const text=report(values,data)
  assert.match(text,/node history-report.mjs 630870 543928 517045 551458/)
  assert.doesNotMatch(text+JSON.stringify(data),/private|secret|\| PullPrice/)
  assert.match(text,/Cold Foil \| 1\.23/)
})

test('only complete, distinct titles reach a reader and only in automatic mode',async t=>{
  const {run,calls}=await session(t)
  for(const values of [[cloud,'id:630870'],[cloud,cloud.replace('price history','price')],[nuu.replace('Cold Foil','Normal')],['Cloud #10'],[cloud,'bad private']]){
    const result=await run(values)
    assert.equal(result.isError,true)
    assert.doesNotMatch(JSON.stringify(result),/bad private/)
    assert.throws(()=>batchSelection(values))
  }
  assert.equal((await run([cloud],'mtg-final-fantasy')).isError,true)
  assert.equal(calls.length,0)
})

test('a mismatched live title cannot seed a cached price or escape through a report',async t=>{
  const {run,client}=await session(t,{row:{printing:'Normal'}})
  assert.equal((await run([nuu])).isError,true)
  const check=await client.callTool({name:'lookupPublicCard',arguments:{edition:'fab-part-the-mistveil',by:'product',value:'543928'}})
  assert.equal(check.isError,true)
  const good=await session(t)
  const data=(await good.run([nuu,normal])).structuredContent
  assert.match(report([nuu,normal],data),/product=543928&compare=551458/)
  for(const patch of [{printing:'Normal'},{card:'wrong'},{name:'other'},{collectorNumber:'other'},{source:'wrong'}]){
    const copy=structuredClone(data)
    Object.assign(copy.products[0],patch)
    assert.throws(()=>report([nuu,normal],copy))
  }
})

test('a title absent in the current feed keeps its place without a price or comparison',async t=>{
  const {run}=await session(t,{exclude:'543928'})
  const data=(await run([nuu,cloud])).structuredContent
  assert.deepEqual(data.missingProductIds,[543928])
  assert.equal(data.comparisonPreview,undefined)
  assert.match(report([nuu,cloud],data),/543928 .*No public match.*\n\| 630870/)
})

test('card links, titles and IDs share a single ordered report with private parameters stripped',async t=>{
  const {run,calls}=await session(t)
  const url=id=>discover({by:'product',value:id}).candidates[0].card
  const values=[url('543928')+'/?token=private#secret',cloud,link,'551458']
  const data=(await run(values)).structuredContent
  assert.deepEqual(data.products.map(p=>p.tcgplayerProductId),[543928,630870,517045,551458])
  const text=report(values,data)
  assert.match(text,/node history-report.mjs 543928 630870 517045 551458/)
  assert.ok(text.includes(url('543928')))
  assert.equal(calls.length,3)
  assert.doesNotMatch(text+JSON.stringify([data,calls]),/private|secret/)
  const broken=await session(t,{row:{card:url('517045')}})
  assert.equal((await broken.run([url('543928')])).isError,true)
})

test('unrecognized, duplicate or out-of-scope card pages stop before any reader call',async t=>{
  const {run,calls}=await session(t)
  const url=discover({by:'product',value:'543928'}).candidates[0].card
  for(const value of [url+'/../other',url+'-unknown',url.replace('.com/','.com.evil/'),
      url.replace('https','http'),url.replace('/cards/','/cards/%2e/'),url+'?x=private\n',nuu,'543928']){
    const result=await run([url,value])
    assert.equal(result.isError,true)
    assert.doesNotMatch(JSON.stringify(result),/private|evil/)
  }
  assert.equal((await run([url],'fab-part-the-mistveil')).isError,true)
  assert.equal(calls.length,0)
})
