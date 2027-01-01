import test from 'node:test'
import assert from 'node:assert/strict'
import {mkdtemp,readFile,writeFile,rm} from 'node:fs/promises'
import {join} from 'node:path'
import {Client} from '@modelcontextprotocol/sdk/client/index.js'
import {StdioClientTransport} from '@modelcontextprotocol/sdk/client/stdio.js'

test('exact printing checks over stdio keep each price on its own product',async t=>{
  const dir=await mkdtemp(join(import.meta.dirname,'.finish-'))
  t.after(()=>rm(dir,{recursive:true,force:true}))
  const server=await readFile(new URL('./pullprice-mcp.mjs',import.meta.url),'utf8')
  const path=join(dir,'test-server.mjs')
  const one={tcgplayerProductId:517045,id:'b1b6bda2-caae-44bb-82c8-36b77d75905f',printing:'Holofoil'}
  const two={tcgplayerProductId:630870,id:'f1792dcd-0445-4e31-b0f5-6e302cc4afe9',printing:'Normal'}
  const mock=`globalThis.fetch=async url=>{
    const u=new URL(url)
    const ids=u.searchParams.get('tcgplayer_ids').split(',').map(Number)
    if(u.searchParams.has('expected_printings')||url.includes('Holofoil')||url.includes('b1b6bda2'))throw Error('private fields sent')
    if(ids[0]===7)return Response.json({error:{type:'plan_upgrade_required'}},{status:403})
    if(ids[0]===8)return Response.json({error:{}},{status:400})
    const rows=${JSON.stringify([two,one])}.filter(x=>ids.includes(x.tcgplayerProductId)).map(x=>({...x,
      name:'Fixture',game:'fixture',setCode:'fixture',collectorNumber:'1',status:'quoted',price:x.printing==='Normal'?13.14:22.34,
      basis:'market',asOf:new Date().toISOString().slice(0,10)}))
    if(ids[0]===9)rows.push({...(${JSON.stringify(one)}),tcgplayerProductId:9,status:'no_quote',price:null})
    return Response.json({source:'tcgcsv_tcgplayer',currency:'USD',marketOnly:true,maxAgeDays:7,data:rows,missing:ids.filter(i=>i===99)})
  }\n`
  await writeFile(path,mock+server)
  const client=new Client({name:'printing-check',version:'1.0.0'})
  await client.connect(new StdioClientTransport({command:process.execPath,args:[path],env:{PATH:process.env.PATH,PULLPRICE_KEY:'fixture'}}))
  t.after(()=>client.close())
  const quote=(ids,pins)=>client.callTool({name:'getCurrentQuotes',arguments:{tcgplayer_ids:ids,expected_printings:pins}})
  const ids=[517045,630870]
  const result=await quote(ids,[one,{...two,printing:'Foil'}])
  assert.equal(result.isError,undefined,JSON.stringify(result.content))
  assert.deepEqual(result.structuredContent.data.map(x=>[x.tcgplayerProductId,x.status,x.price]),
    [[630870,'printing_mismatch',null],[517045,'quoted',22.34]])
  assert(!JSON.stringify(result).includes('13.14'))
  const mismatch=await quote([517045],[{...one,id:two.id}])
  assert.equal(mismatch.structuredContent.data[0].status,'printing_mismatch')
  assert(!JSON.stringify(mismatch).includes('22.34'))
  assert.equal((await quote([517045],[one])).structuredContent.data[0].match,'confirmed')
  assert.equal((await quote([517045])).structuredContent.data[0].match,'headline')
  for(const pins of [[one],[one,one],[two,{...one,tcgplayerProductId:1}]]){
    const bad=await quote(ids,pins)
    assert(bad.isError)
    assert.match(bad.content[0].text,/exactly one/)
  }
  assert.match((await quote([99])).structuredContent.missingNextStep,/searchCards/)
  assert.match((await quote([9])).structuredContent.data[0].nextStep,/blank/)
  assert.match((await quote([8])).content[0].text,/Check product IDs/)
  const denied=await client.callTool({name:'getBatchHistory',arguments:{tcgplayer_ids:[7],days:30}})
  assert.match(denied.content[0].text,/Split the IDs/)
})
