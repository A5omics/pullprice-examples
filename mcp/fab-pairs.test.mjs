import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {Client} from '@modelcontextprotocol/sdk/client/index.js'
import {InMemoryTransport} from '@modelcontextprotocol/sdk/inMemory.js'
import {publicServer} from './public-server.mjs'
import {matchFabPair} from './fab-pairs.mjs'

test('every collector number and both IDs keep the exact page and order through preview',()=>{
  const pairs=JSON.parse(readFileSync(new URL('../fab-marvel-2026-12-30.json',import.meta.url)))
  assert.equal(pairs.length,133)
  assert.equal(new Set(pairs.map(([p])=>p.set_code)).size,17)
  for(const pair of pairs){
    const ids=pair.map(c=>c.tcgplayer_product_id)
    for(const id of [null,...ids]){
      const r=matchFabPair(id===null?pair[0].collector_number.toLowerCase():String(id))
      assert.equal(r.selectedProductId,id)
      assert.equal(r.collectorNumber,pair[0].collector_number)
      assert.equal(r.setCode,pair[0].set_code)
      assert.deepEqual(r.products.map(p=>p.tcgplayerProductId),ids)
      assert.deepEqual(r.products.map(p=>p.cardId),pair.map(c=>c.card_id))
      assert.deepEqual(r.products.map(p=>p.printing),['Normal','Cold Foil'])
      assert.deepEqual(r.lookup,{name:'resolvePublicCardLinks',arguments:{includeMarket:true,
        urls:pair.map(c=>'https://pull-price.com/cards/flesh-blood-tcg/'+c.set_code+'/'+c.slug)}})
      assert.equal(r.preview,'https://api.pull-price.com/try?via=github&product='+ids[0]+'&compare='+ids[1])
    }
  }
})

test('MCP preserves choice, unknowns and rejects malformed or extra fields offline',async t=>{
  let reads=0
  const server=publicServer(()=>{reads++})
  const client=new Client({name:'test',version:'1'})
  const [a,b]=InMemoryTransport.createLinkedPair()
  await Promise.all([server.connect(a),client.connect(b)])
  t.after(async()=>{await client.close();await server.close()})
  const call=args=>client.callTool({name:'matchFabMarvelPair',arguments:args})
  const r=await call({value:' mst001 '})
  assert.deepEqual(JSON.parse(r.content[0].text),r.structuredContent)
  assert.equal(r.structuredContent.selectedProductId,null)
  assert.deepEqual(r.structuredContent.products.map(p=>p.tcgplayerProductId),[551458,543928])
  assert.equal((await call({value:'543928'})).structuredContent.selectedProductId,543928)
  for(const value of ['ZZZ000','999999999']){
    const outside=(await call({value})).structuredContent
    assert.equal(outside.status,'outside_sample')
    assert.deepEqual(outside.products,[])
    assert.equal(outside.preview,undefined)
  }
  for(const args of [{value:'MST001',key:'secret'},{value:0},{value:'MST1'},{value:'https://example.org'},{value:'0543928'}])
    assert.equal((await call(args)).isError,true)
  assert.equal(reads,0)
})
