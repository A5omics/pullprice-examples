import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {execFileSync} from 'node:child_process'
import {fileURLToPath} from 'node:url'
import {Client} from '@modelcontextprotocol/sdk/client/index.js'
import {InMemoryTransport} from '@modelcontextprotocol/sdk/inMemory.js'
import {publicServer} from './public-server.mjs'

async function tool(t) {
  const forbidden=()=>assert.fail('No checklist reads')
  const server=publicServer(forbidden,forbidden)
  const client=new Client({name:'test',version:'1'})
  const [a,b]=InMemoryTransport.createLinkedPair()
  await Promise.all([server.connect(a),client.connect(b)])
  t.after(async()=>{await client.close();await server.close()})
  const name='matchJapanesePokemonIds'
  const metadata=(await client.listTools()).tools.find(x=>x.name===name)
  assert.equal(metadata.annotations.openWorldHint,false)
  assert.equal(metadata.annotations.readOnlyHint,true)
  return args=>client.callTool({name,arguments:args})
}

test('Japanese marketplace IDs preserve both directions, exact printing identity and order',async t=>{
  const call=await tool(t)
  const rows=JSON.parse(readFileSync(new URL('../japanese-ids-2026-12-30.json',import.meta.url)))
  assert.equal(rows.length,421)
  for(const market of ['cardmarket','tcgplayer']){
    for(let i=0;i<rows.length;i+=10){
      const cards=rows.slice(i,i+10).reverse()
      const ids=cards.map(c=>c[market+'ProductId'])
      const response=await call({market,ids})
      const data=response.structuredContent
      assert.deepEqual(data,JSON.parse(response.content[0].text))
      assert.equal(data.next.observedHistory,'node history-report.mjs '+cards.map(c=>c.tcgplayerProductId).join(' '))
      assert.equal(data.next.resolvePublicCardLinks!==undefined,cards.length<=2)
      for(const [j,c] of cards.entries()){
        const entry=data.products[j]
        assert.equal(entry.inputId,ids[j])
        for(const key of ['name','cardId','setCode','tcgplayerProductId','cardmarketProductId','cardUrl'])
          assert.equal(entry[key],c[key])
        assert.equal(entry.collectorNumber,c.number)
        assert.equal(new URL(entry.preview).searchParams.get('product'),String(c.tcgplayerProductId))
        assert(!('price' in entry))
      }
    }
  }
})

test('outside-sample and invalid IDs cannot generate a partial command',async t=>{
  const call=await tool(t)
  const r=await call({market:'tcgplayer',ids:[573596,557270]})
  assert.deepEqual(r.structuredContent.products[1],{inputId:557270,status:'outside_sample'})
  assert.equal(r.structuredContent.next,null)
  for(const ids of [[],[557270,557270],['557270'],[0],[1.2],[1000000000],Array.from({length:11},(_,i)=>i+1)])
    assert.equal((await call({market:'cardmarket',ids})).isError,true)
  for(const args of [{ids:[1]},{market:'guess',ids:[1]},{market:'tcgplayer',ids:[1],url:'invalid'}])
    assert.equal((await call(args)).isError,true)
})

test('stdio lookup gives exact links and a numeric history command without credentials',()=>{
  const file=fileURLToPath(new URL('public-client.mjs',import.meta.url))
  const text=execFileSync(process.execPath,[file,'japanese','cardmarket','557270','551691'],
    {encoding:'utf8',env:{PATH:process.env.PATH,PULLPRICE_KEY:'not-for-output'},timeout:15000})
  assert(!text.includes('not-for-output'))
  const {products,next}=JSON.parse(text)
  assert.equal(next.observedHistory,'node history-report.mjs 573596 574858')
  assert.deepEqual(next.resolvePublicCardLinks.urls,products.map(c=>c.cardUrl))
})
