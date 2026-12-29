import test from 'node:test'
import assert from 'node:assert/strict'
import {Client} from '@modelcontextprotocol/sdk/client/index.js'
import {InMemoryTransport} from '@modelcontextprotocol/sdk/inMemory.js'
import {publicServer} from './public-server.mjs'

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
