import test from 'node:test'
import assert from 'node:assert/strict'
import {Client} from '@modelcontextprotocol/sdk/client/index.js'
import {InMemoryTransport} from '@modelcontextprotocol/sdk/inMemory.js'
import {publicServer, sessionLookup} from './public-server.mjs'

const query = {edition:'pokemon-151',by:'number',value:'199/165'}
async function connect(t,read) {
  const server = publicServer(read)
  const client = new Client({name:'test',version:'1'})
  const [a,b] = InMemoryTransport.createLinkedPair()
  await Promise.all([server.connect(a),client.connect(b)])
  t.after(async()=>{await client.close();await server.close()})
  const {tools} = await client.listTools()
  assert.deepEqual(tools.map(tool=>tool.name),['lookupPublicCard'])
  assert.equal(tools[0].annotations.readOnlyHint,true)
  return params=>client.callTool({name:'lookupPublicCard',arguments:{...query,...params}})
}
test('invalid input cannot trigger a download',async t=>{
  let reads=0
  const call=await connect(t,()=>{reads++})
  for (const bad of [{edition:'https://example.org'},{value:'--help'},{by:'product',value:'0'},
    {by:'name',value:'ab'},{page:0},{by:'name',value:'ab\ncd'},{key:'unexpected'}]) {
    assert.equal((await call(bad)).isError,true)
  }
  assert.equal(reads,0)
})
test('all matches remain distinct with explicit missing values and pagination',async t=>{
  const products=Array.from({length:11},(_,i)=>({tcgplayerProductId:i+1,marketUsdCents:null}))
  const call=await connect(t,async()=>({matches:11,products}))
  const first=await call({})
  assert.deepEqual(JSON.parse(first.content[0].text),first.structuredContent)
  assert.equal(first.structuredContent.matches,11)
  assert.equal(first.structuredContent.nextPage,2)
  const last=(await call({page:2})).structuredContent
  assert.equal(last.nextPage,null)
  assert.deepEqual([...first.structuredContent.products,...last.products],products)
  assert.equal((await call({page:3})).isError,true)
})
test('distinguish no match from a failed feed without leaking the underlying error',async t=>{
  const call=await connect(t,async({by})=>{
    if(by==='name') return {matches:0,products:[]}
    throw new Error('private details')
  })
  assert.equal((await call({by:'name',value:'unknown'})).structuredContent.matches,0)
  const failure=await call({by:'product',value:'517045'})
  assert.equal(failure.isError,true)
  assert.doesNotMatch(JSON.stringify(failure),/private details/)
})

test('one validated search serves concurrent pages and exact IDs within the same set',async t=>{
  let reads=0
  const products=Array.from({length:12},(_,i)=>({tcgplayerProductId:100+i,marketUsdCents:null}))
  const call=await connect(t,async()=>{
    reads++
    await new Promise(resolve=>setTimeout(resolve,30))
    return {checkedUTC:new Date().toISOString().slice(0,10),matches:12,products}
  })
  const pages=await Promise.all([call({}),call({page:2})])
  assert.equal(pages[0].structuredContent.products.length,10)
  assert.equal(pages[1].structuredContent.products.length,2)
  const exact=(await call({by:'product',value:'111'})).structuredContent
  assert.equal(exact.matches,1)
  assert.deepEqual(exact.products,[products[11]])
  assert.equal(reads,1)
  await call({by:'product',value:'112'})
  await call({by:'product',value:'111',edition:'mtg-foundations'})
  assert.equal(reads,3)
})
test('session reuse expires at 60 seconds or next UTC date and evicts older entries',async()=>{
  let reads=0,time=Date.parse('2026-01-01T23:58:30Z')
  const get=sessionLookup(async()=>({
    checkedUTC:new Date(time).toISOString().slice(0,10),matches:1,products:[{tcgplayerProductId:++reads}]
  }),()=>time)
  await get(query)
  time+=59999
  await get(query)
  assert.equal(reads,1)
  time++
  await get(query)
  assert.equal(reads,2)
  time+=30000
  await get(query)
  assert.equal(reads,3)
  for(let i=0;i<6;i++)await get({...query,value:String(i)})
  await get(query)
  assert.equal(reads,10)
})
test('errors, old data and empty matches do not suppress a fresh attempt',async()=>{
  let reads=0
  const get=sessionLookup(async()=>{
    reads++
    if(reads===1)throw new Error('offline')
    if(reads===2)return {checkedUTC:'2025-01-02',matches:1,products:[{}]}
    return {checkedUTC:'2026-01-01',matches:0,products:[]}
  },()=>Date.parse('2026-01-01T06:00Z'))
  await assert.rejects(get(query),/offline/)
  for(let i=0;i<3;i++)await get(query)
  assert.equal(reads,4)
})

test('Prize Pack Series preserves the exact number and edition',async t=>{
  const call=await connect(t,async args=>{
    assert.equal(args.edition,'pokemon-prize-pack-series')
    assert.equal(args.value,'019/189')
    return {matches:1,products:[{tcgplayerProductId:475982}]}
  })
  const r=await call({edition:'pokemon-prize-pack-series',value:'019/189'})
  assert.equal(r.structuredContent.products[0].tcgplayerProductId,475982)
})
