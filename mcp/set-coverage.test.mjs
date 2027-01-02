import test from 'node:test'
import assert from 'node:assert/strict'
import {Client} from '@modelcontextprotocol/sdk/client/index.js'
import {InMemoryTransport} from '@modelcontextprotocol/sdk/inMemory.js'
import {publicServer} from './public-server.mjs'

async function connect(t){
  const server=publicServer(()=>assert.fail('Unexpected checklist request'))
  const client=new Client({name:'test',version:'1'})
  const [a,b]=InMemoryTransport.createLinkedPair()
  await Promise.all([server.connect(a),client.connect(b)])
  t.after(async()=>{await client.close();await server.close()})
  const tool=(await client.listTools()).tools.find(x=>x.name==='searchSetCoverage')
  assert.equal(tool.annotations.readOnlyHint,true)
  assert.equal(tool.annotations.openWorldHint,false)
  return args=>client.callTool({name:tool.name,arguments:args})
}
test('qualified counts and references keep their source and date',async t=>{
  const call=await connect(t)
  const response=await call({code:'psal-2989',game:'magic'})
  const data=response.structuredContent
  assert.deepEqual(data,JSON.parse(response.content[0].text))
  assert.equal(data.measuredUtc,'2027-01-02T03:31:38.430Z')
  assert.match(data.source,/set-index-2027-01-02\.csv$/)
  assert.equal(data.matches,1)
  assert.equal(data.nextPage,null)
  const [r]=data.sets
  assert.deepEqual([r.market,r.products,r.eur_only,r.neither],[1,1674,240,1428])
  assert.equal((await call({query:'151',game:'pokemon'})).structuredContent.matches,1)
  assert.equal((await call({query:'151',game:'pokemon',minMarket:100})).structuredContent.matches,0)
})
test('pagination preserves the inventory filters',async t=>{
  const call=await connect(t)
  const codes=new Set()
  for(let page=1;page<=3;page++){
    const data=(await call({game:'flesh-blood-tcg',minMarket:90,minProducts:100,page})).structuredContent
    assert.equal(data.matches,21)
    assert.equal(data.nextPage,page<3?page+1:null)
    for(const r of data.sets){
      assert.equal(r.game,'flesh-blood-tcg')
      assert.ok(r.products>=100 && r.market*100>=r.products*90)
      codes.add(r.set_code)
    }
  }
  assert.equal(codes.size,21)
})
test('bad inputs and extra fields fail, flag-like text remains a literal query',async t=>{
  const call=await connect(t)
  for(const a of [{query:'\u0000x'},{minMarket:101},{page:0},{page:2,code:'fin-24219'},{url:'https://example.org'},{minProducts:-2}])
    assert.equal((await call(a)).isError,true)
  assert.equal((await call({query:'--help'})).structuredContent.matches,0)
})
