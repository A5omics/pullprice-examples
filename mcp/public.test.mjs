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
  assert.deepEqual(tools.map(tool=>tool.name),['lookupPublicCard','discoverPublicCard','lookupPublicCards','resolvePublicCardLinks','lookupMagicRetail','matchJapanesePokemonIds','matchFabMarvelPair','searchSetCoverage'])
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

import {discover} from './discover.mjs'
import {readFileSync} from 'node:fs'

test('the offline directory preserves every product and returns no prices',()=>{
  const rows=JSON.parse(readFileSync(new URL('public-directory.json',import.meta.url)))
  assert.equal(new Set(rows.map(row=>row[1])).size,3387)
  assert.equal(new Set(rows.map(row=>row[0])).size,7)
  for(const [edition,id,number,name] of rows) {
    const r=discover({by:'product',value:String(id)})
    assert.equal(r.matches,1)
    const [p]=r.candidates
    assert.deepEqual(p.lookup,{edition,by:'product',value:String(id)})
    assert.equal(p.preview,'https://api.pull-price.com/try?via=github&product='+id)
    assert.equal(p.name,name)
    assert.equal(p.collectorNumber,number)
    assert.ok(!('marketUsdCents' in p))
  }
})
test('search paginates, preserves leading zeros and handles misses and malformed input',()=>{
  const q={by:'name',value:'CHARIZARD'}
  const a=discover(q), b=discover({...q,page:a.nextPage})
  assert.equal(a.matches,12)
  assert.equal(b.nextPage,null)
  assert.equal(new Set([...a.candidates,...b.candidates].map(r=>r.tcgplayerProductId)).size,12)
  assert.equal(discover({by:'number',value:'86/198'}).matches,0)
  assert.equal(discover({by:'number',value:'mst001'}).matches,2)
  assert.equal(discover({by:'name',value:'Cloud Midgar Mercenary'}).matches>=2,true)
  for (const args of [{page:3},{page:0},{value:'***'},{value:'a\nbc'},{by:'product',value:'01'},{by:'number',value:'--help'}]) assert.throws(()=>discover({...q,...args}))
})
test('unknown edition can be resolved offline, then either exact product checked',async t=>{
  const reads=[]
  const server=publicServer(async args=>{
    reads.push(args)
    return {matches:1,products:[{tcgplayerProductId:Number(args.value)}]}
  })
  const client=new Client({name:'discovery',version:'1'})
  const [a,b]=InMemoryTransport.createLinkedPair()
  await Promise.all([server.connect(a),client.connect(b)])
  t.after(async()=>{await client.close();await server.close()})
  const search=args=>client.callTool({name:'discoverPublicCard',arguments:args})
  const link=await search({by:'product',value:'https://www.tcgplayer.com/product/517045?ref=private'})
  assert.deepEqual(link.structuredContent,discover({by:'product',value:'517045'}))
  assert.ok(!JSON.stringify(link).includes('private'))
  const result=await search({by:'number',value:'086/198'})
  assert.deepEqual(JSON.parse(result.content[0].text),result.structuredContent)
  const {candidates}=result.structuredContent
  assert.deepEqual((await search({by:'name',value:'Gardevoir ex #086/198'})).structuredContent.candidates,candidates)
  assert.equal((await search({by:'name',value:'Cloud #10'})).structuredContent.matches,1)
  assert.equal((await search({by:'name',value:'Cloud #'})).isError,true)
  assert.deepEqual(candidates.map(p=>p.tcgplayerProductId),[518689,487951])
  assert.equal((await search({by:'name',value:'ab'})).isError,true)
  assert.equal((await search(query)).structuredContent.edition,query.edition)
  const edition='pokemon-scarlet-violet'
  const scoped=(await search({by:'name',value:'Gardevoir ex #086/198',edition})).structuredContent
  assert.deepEqual(scoped.candidates,[candidates[1]])
  assert.deepEqual(scoped.setCounts,{'pokemon-prize-pack-series':1,[edition]:1})
  assert.equal(scoped.matches,1)
  assert.ok(!scoped.comparisonPreview && !scoped.comparisonLookup)
  const wrong=(await search({by:'number',value:'086/198',edition:'pokemon-151'})).structuredContent
  assert.equal(wrong.matches,0)
  assert.deepEqual(wrong.candidates,[])
  assert.match(wrong.next,/setCounts/)
  const padded=(await search({by:'number',value:'86/198',edition})).structuredContent
  assert.deepEqual(padded.numberSuggestions,[candidates[1]])
  assert.equal(padded.matches,0)
  for (const args of [{by:'product',value:'487951',edition},{...query,edition:'other'},{...query,page:2}])
    assert.equal((await search(args)).isError,true)
  assert.deepEqual(reads,[])
  for (const p of candidates) {
    const quote=await client.callTool({name:'lookupPublicCard',arguments:p.lookup})
    assert.equal(quote.structuredContent.products[0].tcgplayerProductId,p.tcgplayerProductId)
  }
  assert.deepEqual(reads.map(r=>r.edition),['pokemon-prize-pack-series','pokemon-scarlet-violet'])
})

test('combined searches preserve exact numbers, variants and unknowns',()=>{
  const ids=value=>discover({by:'name',value}).candidates.map(c=>c.tcgplayerProductId)
  assert.deepEqual(ids('Cloud #10'),[630870])
  assert.deepEqual(ids('Nuu #mst001'),[543928,551458])
  assert.deepEqual(ids('Charizard ex #199/165'),[517045])
  assert.deepEqual(ids('Angelo #19 // 20'),[637054])
  for(const miss of ['Cloud #010','Gardevoir ex #86/198','Cloud #MST001'])assert.deepEqual(ids(miss),[])
  for(const bad of ['Cloud #','Cloud ##10','Cloud #10#12','Cl #10','Cloud #*'])assert.throws(()=>ids(bad))
  const rows=JSON.parse(readFileSync(new URL('public-directory.json',import.meta.url)))
  for(const [,id,number,name] of rows)if(number)assert.ok(ids(name+' #'+number).includes(id),String(id))
})

test('live name plus number rejects malformed terms before fetching a set',async t=>{
  const calls=[]
  const call=await connect(t,async args=>{
    calls.push(args.value)
    return {matches:0,products:[]}
  })
  for(const value of ['Cloud #','Cloud ##10','Cloud #10#12','Cl #10','Cloud #*']){
    assert.equal((await call({by:'name',value})).isError,true)
  }
  const result=await call({by:'name',value:'Charizard ex #199/165'})
  assert.equal(result.structuredContent.matches,0)
  assert.deepEqual(calls,['Charizard ex #199/165'])
})

test('product links resolve locally and reuse the numeric lookup without forwarding the URL',async t=>{
  const reads=[]
  const call=await connect(t,async args=>{
    reads.push(args)
    return {checkedUTC:new Date().toISOString().slice(0,10),matches:1,products:[{tcgplayerProductId:517045}]}
  })
  const by='product'
  const expected=discover({by,value:'517045'})
  for (const value of ['https://www.tcgplayer.com/product/517045/charizard?tracking='+'x'.repeat(200),
    'tcgplayer.com/product/517045#details','http://TCGplayer.com/product/517045?ref=abc','id:517045','517045']) {
    assert.deepEqual(discover({by,value}),expected)
    const result=await call({by,value})
    assert.equal(result.structuredContent.products[0].tcgplayerProductId,517045)
  }
  assert.deepEqual(reads,[{edition:'pokemon-151',by,value:'517045'}])
})

test('invalid product links and overlong names trigger no reads',async t=>{
  let reads=0
  const call=await connect(t,()=>{reads++})
  for (const value of ['https://tcgplayer.com.example.org/product/517045','https://tcgplayer.com@other.org/product/517045',
    'tcgplayer.com/product/517045/../../product/630870','tcgplayer.com/product/517045x','tcgplayer.com/product/01',
    'tcgplayer.com/product/517045?ref='+'x'.repeat(512),'id:0','517045?x','tcgplayer.com/product/51\n7045']) {
    assert.throws(()=>discover({by:'product',value}))
    assert.equal((await call({by:'product',value})).isError,true)
  }
  assert.equal((await call({by:'name',value:'a'.repeat(161)})).isError,true)
  assert.equal((await call({by:'name',value:'https://www.tcgplayer.com/product/517045'})).isError,true)
  assert.equal(reads,0)
})

test('public batch validates every input before reading and passes only unique numeric IDs',async t=>{
  const reads=[]
  const server=publicServer(undefined,async (edition,ids)=>{
    reads.push({edition,ids})
    if(ids.includes('1'))throw Error('private')
    return {matches:1,products:[{tcgplayerProductId:517045}],missingProductIds:[630870]}
  })
  const client=new Client({name:'batch',version:'1'})
  const [a,b]=InMemoryTransport.createLinkedPair()
  await Promise.all([server.connect(a),client.connect(b)])
  t.after(async()=>{await client.close();await server.close()})
  const call=(values,edition='pokemon-151')=>client.callTool({name:'lookupPublicCards',arguments:{edition,values}})
  for(const values of [[],['00'],['517045','id:517045'],['517045','https://example.org/product/123'],
    Array.from({length:11},(_,i)=>String(i+1))])assert.equal((await call(values)).isError,true)
  assert.equal((await call(['517045'],'other')).isError,true)
  assert.deepEqual(reads,[])
  const ok=await call(['https://www.tcgplayer.com/product/517045?ref=private','id:630870'])
  assert.deepEqual(reads,[{edition:'pokemon-151',ids:['517045','630870']}])
  assert.deepEqual(ok.structuredContent.missingProductIds,[630870])
  assert.equal(ok.structuredContent.catalogChecks[0].candidate.edition,'mtg-final-fantasy')
  assert.equal(ok.structuredContent.catalogChecks[0].tcgplayerProductId,630870)
  assert.ok(!ok.structuredContent.comparisonPreview)
  assert.deepEqual(JSON.parse(ok.content[0].text),ok.structuredContent)
  const fail=await call(['1'])
  assert.equal(fail.isError,true)
  assert.ok(!JSON.stringify(fail).includes('private'))
})

test('a comparison supplies single rows without leaking batch metadata or reusing missing products',async()=>{
  let now=Date.parse('2026-12-29T23:59:30Z'),reads=0,batches=0
  const edition=query.edition, row={tcgplayerProductId:517045,marketUsdCents:null}
  const get=sessionLookup(async()=>{reads++;return {matches:0,products:[]}},()=>now,async()=>{
    batches++
    return {source:'csv',checkedUTC:new Date(now).toISOString().slice(0,10),matches:1,products:[row],missingProductIds:[2]}
  })
  const one={edition,by:'product',value:'517045'}
  await get.batch(edition,['517045','2'])
  assert.deepEqual(await get(one),{source:'csv',checkedUTC:'2026-12-29',matches:1,products:[row]})
  assert.equal(reads,0)
  await get({...one,value:'2'})
  await get({...one,edition:'mtg-foundations'})
  await get(query)
  assert.equal(reads,3)
  now+=30000
  await get(one)
  assert.equal(reads,4)
  await get.batch(edition,['517045'])
  now+=60000
  await get(one)
  assert.equal(reads,5)
  assert.equal(batches,2)
})

test('a fresh batch supersedes earlier pending searches and out-of-order batches',async()=>{
  const edition=query.edition, day='2026-12-29'
  let finishSearch,finishBatch,reads=0
  const result=cents=>({checkedUTC:day,matches:1,products:[{tcgplayerProductId:1,marketUsdCents:cents}]})
  const get=sessionLookup(()=>new Promise(resolve=>{finishSearch=resolve}),()=>Date.parse(day),
    async()=>++reads===1?new Promise(resolve=>{finishBatch=resolve}):result(20))
  const args={edition,by:'product',value:'1'}
  const search=get(args),batch=get.batch(edition,['1'])
  await get.batch(edition,['1'])
  assert.equal((await get(args)).products[0].marketUsdCents,20)
  finishSearch(result(10))
  finishBatch(result(15))
  await Promise.all([search,batch])
  assert.equal((await get(args)).products[0].marketUsdCents,20)
  assert.equal(reads,2)
})

test('comparison preview keeps both normalized IDs and never picks a partial pair',async t=>{
  const server=publicServer(undefined,async (_,ids)=>{
    const products=ids.filter(id=>id!=='9').map(id=>({tcgplayerProductId:Number(id),marketUsdCents:null}))
    return {products,matches:products.length,missingProductIds:ids.includes('9')?[9]:[]}
  })
  const client=new Client({name:'preview',version:'1'})
  const [a,b]=InMemoryTransport.createLinkedPair()
  await Promise.all([server.connect(a),client.connect(b)])
  t.after(async()=>{await client.close();await server.close()})
  const call=async values=>{
    const r=await client.callTool({name:'lookupPublicCards',arguments:{edition:'fab-part-the-mistveil',values}})
    assert.deepEqual(JSON.parse(r.content[0].text),r.structuredContent)
    return r.structuredContent.comparisonPreview
  }
  assert.equal(await call(['https://www.tcgplayer.com/product/543928?tracking=private','id:551458']),
    'https://api.pull-price.com/try?via=github&product=543928&compare=551458')
  for(const values of [['1'],['1','9'],['1','2','3'],['1','2','9']])assert.equal(await call(values),undefined)
})

test('snapshot misses retain only the normalized ID in the full catalog handoff',()=>{
  const missing=discover({by:'product',value:'https://www.tcgplayer.com/product/8989/foo?ref=private'})
  assert.equal(missing.matches,0)
  assert.deepEqual(missing.candidates,[])
  assert.deepEqual(missing.catalogChecks,[{tcgplayerProductId:8989,preview:'https://api.pull-price.com/try?via=github&product=8989'}])
  assert.ok(!JSON.stringify(missing).includes('private'))
  for(const [by,value] of [['name','Black Lotus'],['number','8989'],['product','517045']])
    assert.ok(!('catalogChecks' in discover({by,value})))
})

test('single misses suggest the exact other edition without another download or a price',async t=>{
  let reads=0
  const call=await connect(t,async()=>{reads++;return {matches:0,products:[]}})
  const miss=(await call({by:'product',value:'id:630870'})).structuredContent
  assert.equal(miss.matches,0)
  assert.deepEqual(miss.products,[])
  assert.deepEqual(miss.catalogChecks[0].candidate,discover({by:'product',value:'630870'}).candidates[0])
  assert.ok(!JSON.stringify(miss).includes('marketUsdCents'))
  assert.equal(reads,1)
  const same=(await call({by:'product',value:'517045'})).structuredContent
  assert.ok(!same.catalogChecks[0].candidate)
  assert.ok(!(await call({by:'name',value:'No match'})).structuredContent.catalogChecks)
})

test('auto checks a pair by exact ID across public sets and fails closed on download error',async t=>{
  const reads=[]
  let offline=false
  const server=publicServer(undefined,async (edition,ids)=>{
    reads.push([edition,ids])
    if(offline && edition==='pokemon-151') throw Error('private details')
    const products=ids.map(id=>({tcgplayerProductId:Number(id),marketUsdCents:null}))
    return {source:'feed/'+edition,checkedUTC:'2026-12-30',matches:ids.length,products,missingProductIds:[]}
  })
  const client=new Client({name:'compare',version:'1'})
  const [a,b]=InMemoryTransport.createLinkedPair()
  await Promise.all([server.connect(a),client.connect(b)])
  t.after(async()=>{await client.close();await server.close()})
  const call=(...values)=>client.callTool({name:'lookupPublicCards',arguments:{edition:'auto',values}})
  for(const values of [[],Array.from({length:11},(_,i)=>String(i+1)),['1','id:1'],['1','https://example.org/product/2']])
    assert.equal((await call(...values)).isError,true)
  assert.deepEqual(reads,[])
  const pair=(await call('https://tcgplayer.com/product/630870?q=private','517045')).structuredContent
  assert.deepEqual(reads,[['mtg-final-fantasy',['630870']],['pokemon-151',['517045']]])
  assert.deepEqual(pair.products.map(p=>[p.tcgplayerProductId,p.source,p.marketUsdCents]),
    [[630870,'feed/mtg-final-fantasy',null],[517045,'feed/pokemon-151',null]])
  assert.match(pair.comparisonPreview,/product=630870&compare=517045$/)
  await call('543928','551458')
  assert.equal(reads.length,3)
  assert.deepEqual(reads[2],['fab-part-the-mistveil',['543928','551458']])
  const partial=(await call('1','517045')).structuredContent
  assert.deepEqual(partial.unresolvedProductIds,[1])
  assert.deepEqual(partial.missingProductIds,[1])
  assert.equal(partial.catalogChecks[0].tcgplayerProductId,1)
  assert.ok(!partial.comparisonPreview)
  offline=true
  const failed=await call('630870','517045')
  assert.ok(failed.isError && !failed.structuredContent)
  assert.ok(!JSON.stringify(failed).includes('private'))
})

test('omitted zeros offer unpriced choices without changing exact matches',()=>{
  const miss=discover({by:'name',value:'Gardevoir ex #86/198'})
  assert.equal(miss.matches,0)
  assert.deepEqual(miss.candidates,[])
  assert.deepEqual(miss.numberSuggestions.map(x=>x.tcgplayerProductId),[518689,487951])
  assert.equal(discover({by:"number",value:"01/198"}).numberSuggestions[0].collectorNumber,"001/198")
  assert.deepEqual(miss.numberSuggestions,discover({by:'number',value:'86/198'}).numberSuggestions)
  for(const row of miss.numberSuggestions) {
    assert.equal(row.collectorNumber,'086/198')
    assert.equal(row.preview,'https://api.pull-price.com/try?via=github&product='+row.tcgplayerProductId)
    assert.equal(row.lookup.value,String(row.tcgplayerProductId))
    assert.ok(!('marketUsdCents' in row))
  }
  for (const value of ['86/0198','086/198','00086/198','86/9999','MST001','10'])
    assert.ok(!discover({by:'number',value}).numberSuggestions)
  assert.ok(!discover({by:'name',value:'Cloud #86/198'}).numberSuggestions)
})
test('live miss only suggests within a selected set and never reads a second time',async t=>{
  let n=0
  const call=await connect(t,async()=>{n++;return {matches:0,products:[]}})
  for(const [edition,id] of [['pokemon-scarlet-violet',487951],['pokemon-prize-pack-series',518689],['pokemon-151',null]]){
    const data=(await call({edition,by:'name',value:'Gardevoir ex #86/198'})).structuredContent
    assert.deepEqual(data.products,[])
    assert.equal(data.matches,0)
    assert.deepEqual(data.numberSuggestions?.map(p=>p.tcgplayerProductId)??[],id?[id]:[])
  }
  assert.equal(n,3)
})

test('only a complete pair of directory candidates offers comparison arguments and a history form',()=>{
  for(const [value,values] of [['Gardevoir ex #086/198',['518689','487951']],['Nuu #MST001',['543928','551458']]]){
    const r=discover({by:'name',value})
    assert.deepEqual(r.comparisonLookup,{edition:'auto',values})
    assert.equal(r.comparisonPreview,'https://api.pull-price.com/try?via=github&product='+values[0]+'&compare='+values[1])
  }
  for(const [value,page] of [['Gardevoir ex #86/198',1],['Cloud #10',1],['Nuu',1],['Charizard',2]]){
    const r=discover({by:'name',value,page})
    assert.ok(!('comparisonLookup' in r || 'comparisonPreview' in r))
  }
})

test('unmarked collector clues suggest identities only after a title miss',()=>{
  for (const [value,ids] of [['Cloud 10',[630870]],['Angelo 19 // 20',[637054]],
      ['Traveling Chocobo 551a',[630946]],['Rhinar WTR001 // WTR075',[225292]],['Nuu mst001',[543928,551458]],
      ['Gardevoir ex 86/198',[518689,487951]]]) {
    const result=discover({by:'name',value})
    assert.equal(result.matches,0)
    assert.deepEqual(result.candidates,[])
    assert.deepEqual(result.numberSuggestions.map(c=>c.tcgplayerProductId),ids)
    assert.ok(!result.comparisonLookup && !result.comparisonPreview)
    assert.ok(result.numberSuggestions.every(c=>!('marketUsdCents' in c)))
  }
  for(const value of ['Cloud 010','Nuu MST002999','Cloud MST001','Nuu 1/2/3','Cl 10','Cloud 10 extra','Gardevoir ex 86/0198'])
    assert.ok(!discover({by:'name',value}).numberSuggestions)
  const full=discover({by:'name',value:'Gardevoir ex 086/198'})
  assert.equal(full.matches,2)
  assert.ok(!full.numberSuggestions)
})

test('live unmarked collector clues stay in the selected set with no extra fetch',async t=>{
  let reads=0
  const call=await connect(t,async()=>{reads++;return {matches:0,products:[]}})
  for(const [edition,id] of [['mtg-final-fantasy',630870],['mtg-foundations',null]]){
    const r=(await call({edition,by:'name',value:'Cloud 10'})).structuredContent
    assert.equal(r.matches,0)
    assert.deepEqual(r.products,[])
    assert.deepEqual(r.numberSuggestions?.map(c=>c.tcgplayerProductId)??[],id?[id]:[])
  }
  assert.equal(reads,2)
})

test('every numbered directory printing can be found or suggested with a space before its code',()=>{
  const rows=JSON.parse(readFileSync(new URL('public-directory.json',import.meta.url)))
  for(const [,id,code,name] of rows){
    if(!code)continue
    const value=name+' '+code
    const data=discover({by:'name',value})
    const choices=[...data.candidates,...(data.numberSuggestions??[])]
    assert.ok(choices?.some(c=>c.tcgplayerProductId===id),value+' '+id)
  }
})

test('a literal title hit cannot hide an alternate printing with the same number',()=>{
  const r=discover({by:'name',value:'Dodrio 085/165'})
  assert.equal(r.matches,1)
  assert.deepEqual(r.candidates.map(c=>c.tcgplayerProductId),[565454])
  assert.deepEqual(r.numberSuggestions.map(c=>c.tcgplayerProductId),[516654])
  assert.ok(!r.comparisonLookup)
})

const links=['https://pull-price.com/cards/pokemon/prize-pack-series-cards-22880/dodrio-085-165-cosmos-holo-085-165',
  'https://pull-price.com/cards/pokemon/mew-23237/dodrio-085-165']
async function linkTool(t){
  const server=publicServer()
  const client=new Client({name:'links',version:'1'})
  const [a,b]=InMemoryTransport.createLinkedPair()
  await Promise.all([server.connect(a),client.connect(b)])
  t.after(async()=>{await client.close();await server.close()})
  return urls=>client.callTool({name:'resolvePublicCardLinks',arguments:{urls}})
}
test('malformed, repeated and foreign links never start requests or expose fetch errors',async t=>{
  const call=await linkTool(t)
  let calls=0
  t.mock.method(globalThis,'fetch',async()=>{calls++;throw Error('private details')})
  for (const urls of [[],[...links,links[0]],[links[0],links[0]+'?test'],[links[0],'https://example.com'],['http://localhost']]){
    assert.equal((await call(urls)).isError,true)
  }
  assert.equal(calls,0)
  const failed=await call(links)
  assert.equal(failed.isError,true)
  assert.equal(calls,2)
  assert.doesNotMatch(JSON.stringify(failed),/private details/)
})
test('resolve same-number printings in input order and withhold unverified price handoffs',async t=>{
  const call=await linkTool(t)
  const prop=(name,value)=>({'@type':'PropertyValue',name,value})
  let patch={}
  const seen=[]
  t.mock.method(globalThis,'fetch',async url=>{
    seen.push(url)
    const i=links.indexOf(url)
    const product={'@type':'Product',name:'Dodrio',url,'@id':url+'#card',
      identifier:[prop('TCGplayer product ID',i?'516654':'565454'),prop('PullPrice card ID','77946dc2-4d7c-4b7d-8b11-e3a1ce36c31'+i)],
      additionalProperty:[prop('Set',i?'151':'Prize Pack'),prop('Collector number','085/165'),prop('Headline printing','Holofoil')],
      ...(i?patch:{})}
    return new Response('<link rel="canonical" href="'+url+'"><script type="application/ld+json">'+JSON.stringify(product)+'</script>',{headers:{'content-type':'text/html'}})
  })
  const r=await call([links[1]+'?private=1',links[0]+'#card'])
  assert.deepEqual(seen,[links[1],links[0]])
  assert.deepEqual(JSON.parse(r.content[0].text),r.structuredContent)
  assert.deepEqual(r.structuredContent.comparisonLookup,{edition:'auto',values:['516654','565454']})
  assert.deepEqual(r.structuredContent.cards[0].lookup,{edition:'pokemon-151',by:'product',value:'516654'})
  assert.equal((await call([links[0]])).structuredContent.comparisonLookup,undefined)
  for(patch of [{isRelatedTo:{}},{additionalProperty:[prop('Set','151'),prop('Collector number','85/165'),prop('Headline printing','Holofoil')]},
    {identifier:[prop('TCGplayer product ID','999999999'),prop('PullPrice card ID','77946dc2-4d7c-4b7d-8b11-e3a1ce36c311')]}]){
    const result=(await call(links)).structuredContent
    assert.equal(result.cards[1].lookup,undefined)
    assert.equal(result.comparisonLookup,undefined)
    assert.equal(result.apiWatch,undefined)
  }
})

test('every public card page maps to its own directory identity offline',()=>{
  const rows=JSON.parse(readFileSync(new URL('public-directory.json',import.meta.url)))
  const urls=JSON.parse(readFileSync(new URL('public-pages.json',import.meta.url)))
  assert.equal(Object.keys(urls).length,rows.length)
  for(const [edition,id,number,name] of rows){
    const card=urls[id]
    const r=discover({by:'card',value:card+'/?ref=search#details'})
    assert.equal(r.matches,1)
    const [c]=r.candidates
    assert.deepEqual([c.edition,c.tcgplayerProductId,c.collectorNumber,c.name,c.card],[edition,id,number,name,card])
    assert.equal(c.marketUsdCents,undefined)
    assert.ok(!JSON.stringify(r).includes('ref=search'))
  }
})
test('card lookup distinguishes missing pages and unsafe input',()=>{
  const missing=discover({by:'card',value:'https://pull-price.com/cards/pokemon/unknown/unknown'})
  assert.equal(missing.matches,0)
  assert.match(missing.next,/resolvePublicCardLinks/)
  for(const value of ['https://pull-price.com.example/cards/game/set/id','https://pull-price.com/cards/game/../id','http://pull-price.com/cards/game/set/id','https://pull-price.com/cards/game/set/id%2Fx'])
    assert.throws(()=>discover({by:'card',value}))
})

test('public MCP guide provides parseable server settings and exact Dodrio tool arguments',()=>{
  const guide=readFileSync(new URL('README.md',import.meta.url),'utf8')
  const examples=Array.from(guide.matchAll(/^```json\r?\n([\s\S]*?)^```\r?$/gm),m=>JSON.parse(m[1]))
  assert.deepEqual(examples.find(x=>x.mcpServers)?.mcpServers['pullprice-public'],{
    command:'node',args:['/absolute/path/to/pullprice-examples/mcp/public-server.mjs']
  })
  assert.deepEqual(examples.find(x=>x.urls),{urls:links})
  assert.ok(guide.includes('node public-client.mjs links '+links.join(' ')))
  assert.deepEqual(examples.find(x=>x.includeMarket),{urls:links,includeMarket:true})
  assert.ok(guide.includes('node public-client.mjs prices '+links.join(' ')))
})

test('public links prepare one authenticated watch request for cards beyond the snapshot',async t=>{
  const {run}=await import('./workflow.mjs')
  const call=await linkTool(t)
  const outside='https://pull-price.com/cards/yugioh/ioc-237/dark-magician-of-chaos-ioc-065'
  const inside=links[1]
  const ids=[23152,516654]
  const pins=['77cb4949-987a-48c4-bff3-f56164fbc437','9f0a1519-ce0d-4b76-bfa0-49b5cfa1feb6']
  const seen=[]
  const prop=(name,value)=>({'@type':'PropertyValue',name,value})
  let skip='',related=false,finish='Unlimited'
  t.mock.method(globalThis,'fetch',async url=>{
    seen.push(url)
    const i=[outside,inside].indexOf(url)
    assert.notEqual(i,-1)
    const product={'@type':'Product',url,'@id':url+'#card',name:'Do not copy $(private)',
      identifier:[prop('TCGplayer product ID',String(ids[i])),prop('PullPrice card ID',pins[i])],
      additionalProperty:[prop('Set','Example'),prop('Collector number',i?'085/165':'IOC-065'),
        prop('Headline printing',i?'Holofoil':finish)].filter(x=>i||x.name!==skip)}
    if(related&&!i)product.isRelatedTo={}
    return new Response('<link rel="canonical" href="'+url+'"><script type="application/ld+json">'+JSON.stringify(product)+'</script>',{headers:{'content-type':'text/html'}})
  })
  const result=(await call([outside+'?private=1',inside])).structuredContent
  assert.deepEqual(seen,[outside,inside])
  assert.equal(result.comparisonLookup,undefined)
  assert.equal(result.cards[0].lookup,undefined)
  const command='node client.mjs watch '+ids.map((id,i)=>id+':'+pins[i]+':f-'+Buffer.from(i?'Holofoil':'Unlimited').toString('base64url')).join(' ')
  assert.equal(result.apiWatch.quotes,command)
  assert.equal(result.apiWatch.history,command+' --days 30')
  assert.equal(result.apiWatch.signup,'https://api.pull-price.com/try?via=github&product=23152&compare=516654#selected-api')
  for(const key of ['quotes','history']){
    const calls=[]
    const out=await run(async(name,args)=>{
      calls.push([name,args])
      return {data:[{tcgplayerProductId:23152,id:pins[1],price:99}],missing:[516654]}
    },result.apiWatch[key].split(' ').slice(2))
    assert.deepEqual(calls,[key==='quotes'?['getCurrentQuotes',{tcgplayer_ids:ids,max_age_days:7}]:
      ['getBatchHistory',{tcgplayer_ids:ids,days:30,view:'summary'}]])
    assert.deepEqual(out.data.map(x=>x.status),['printing_mismatch','missing'])
    assert.ok(out.data.every(x=>x.price==null))
  }
  const single=(await call([outside])).structuredContent.apiWatch
  assert.equal(single.quotes,command.split(' ').slice(0,4).join(' '))
  assert.equal(single.signup,'https://api.pull-price.com/try?via=github&product=23152#selected-api')
  for(skip of ['Headline printing','Collector number'])assert.equal((await call([outside,inside])).structuredContent.apiWatch,undefined)
  skip=''
  finish='Cold Foil $(echo BAD); 雪'
  const encoded=(await call([outside])).structuredContent.apiWatch.quotes
  assert.match(encoded,/^node client\.mjs watch 23152:[a-f0-9-]+:f-[a-zA-Z0-9_-]+$/)
  assert.equal(Buffer.from(encoded.split(':f-')[1],'base64url').toString(),finish)
  finish='x'.repeat(257)
  assert.equal((await call([outside])).structuredContent.apiWatch,undefined)
  finish='Unlimited'
  related=true
  assert.equal((await call([outside])).structuredContent.apiWatch,undefined)
})

test('opt-in card link prices join only verified checklist identities and preserve missing prices',async t=>{
  const calls=[]
  let mode='normal'
  const server=publicServer(()=>assert.fail(),async (edition,ids)=>{
    calls.push([edition,ids])
    if(mode==='failed') throw Error('private problem')
    const products=mode==='absent'?[]:ids.map(id=>({
      tcgplayerProductId:Number(id),card:links[id==='516654'?1:0],
      collectorNumber:'085/165',printing:'Holofoil',asOf:'2026-12-27',
      basis:'market',status:'quoted',marketUsdCents:112,
      ...({ask:{basis:'low_ask',status:'not_market',marketUsdCents:null},
           stale:{status:'too_old',marketUsdCents:null},finish:{printing:'Normal'},
           url:{card:'other'},number:{collectorNumber:'85/165'}}[mode]??{})
    }))
    return {matches:products.length,products,source:'https://api.pull-price.com/prices/'+edition+'.csv',checkedUTC:'2026-12-29'}
  })
  const client=new Client({name:'market',version:'1'})
  const [a,b]=InMemoryTransport.createLinkedPair()
  await Promise.all([server.connect(a),client.connect(b)])
  t.after(async()=>{await client.close();await server.close()})
  const prop=(name,value)=>({'@type':'PropertyValue',name,value})
  t.mock.method(globalThis,'fetch',async url=>{
    const i=links.indexOf(url)
    const product={'@type':'Product',name:'Dodrio',url,'@id':url+'#card',
      identifier:[prop('TCGplayer product ID',i?'516654':'565454'),prop('PullPrice card ID','77946dc2-4d7c-4b7d-8b11-e3a1ce36c31'+i)],
      additionalProperty:[prop('Set','Test'),prop('Collector number','085/165'),prop('Headline printing','Holofoil')],
      ...(mode==='related'?{isRelatedTo:{}}:{})}
    return new Response('<link rel="canonical" href="'+url+'"><script type="application/ld+json">'+JSON.stringify(product)+'</script>',{headers:{'content-type':'text/html'}})
  })
  const call=(args={})=>client.callTool({name:'resolvePublicCardLinks',arguments:{urls:links,...args}})
  assert.equal((await call()).structuredContent.cards[0].market,undefined)
  assert.ok((await call({includeMarket:'true'})).isError)
  assert.equal(calls.length,0)
  const pair=await call({includeMarket:true,urls:[links[1],links[0]]})
  assert.deepEqual(pair.structuredContent,JSON.parse(pair.content[0].text))
  assert.deepEqual(pair.structuredContent.cards.map(c=>[c.productId,c.market.marketUsdCents]),[[516654,112],[565454,112]])
  assert.deepEqual(calls,[['pokemon-151',['516654']],['pokemon-prize-pack-series',['565454']]])
  for(const [key,status] of Object.entries({ask:'not_market',stale:'too_old',finish:'identity_mismatch',
    number:'identity_mismatch',url:'identity_mismatch',absent:'missing_product',failed:'checklist_unavailable',related:'unverified_or_unsupported'})){
    mode=key
    const before=calls.length
    const result=await call({includeMarket:true,urls:[links[0]]})
    const {market}=result.structuredContent.cards[0]
    assert.equal(market.status,status)
    assert.equal(market.marketUsdCents,null)
    assert.equal(calls.length,before+(mode==='related'?0:1))
    assert.doesNotMatch(JSON.stringify(result),/private problem/)
  }
})

test('Magic retail refuses non-card paths and mixed inputs without exposing link data',async t=>{
  const server=publicServer()
  const client=new Client({name:'test',version:'1'})
  const [a,b]=InMemoryTransport.createLinkedPair()
  await Promise.all([server.connect(a),client.connect(b)])
  t.after(async()=>{await client.close();await server.close()})
  const {tools}=await client.listTools()
  const tool=tools.find(x=>x.name==='lookupMagicRetail')
  assert.equal(tool.annotations.readOnlyHint,true)
  assert.match(tool.description,/Never treat these as market prices/)
  for(const urls of [['--history'],['https://other.invalid/cards/magic/abc/def?private'],[
    'https://pull-price.com/cards/magic/abc/def?private','https://pull-price.com/cards/pokemon/abc/def']]){
    const result=await client.callTool({name:tool.name,arguments:{urls}})
    assert.equal(result.isError,true)
    assert.doesNotMatch(JSON.stringify(result),/private|other.invalid/)
  }
})

test('auto routes up to ten interleaved IDs once per set with two concurrent reads at most',async t=>{
  const reads=[]
  let busy=0,peak=0,mode='ok'
  const server=publicServer(undefined,async (edition,ids)=>{
    reads.push([edition,ids])
    peak=Math.max(peak,++busy)
    await new Promise(resolve=>setTimeout(resolve,edition==='pokemon-151'?12:1))
    busy--
    if(mode==='down' && edition==='fab-part-the-mistveil') throw Error('private details')
    const products=ids.filter(id=>mode!=='missing'||id!=='517045').reverse()
      .map(id=>({tcgplayerProductId:Number(id),marketUsdCents:null}))
    if(mode==='swap' && edition==='pokemon-151') products[0].tcgplayerProductId=630870
    return {source:'csv/'+edition,checkedUTC:mode==='rollover'&&edition==='pokemon-151'?'2026-12-31':'2026-12-30',
      products,matches:products.length}
  })
  const client=new Client({name:'mixed',version:'1'})
  const [a,b]=InMemoryTransport.createLinkedPair()
  await Promise.all([server.connect(a),client.connect(b)])
  t.after(async()=>{await client.close();await server.close()})
  const call=values=>client.callTool({name:'lookupPublicCards',arguments:{edition:'auto',values}})
  const ids=['517045','630870','551458','516654','518689','487951','594400','225250','543928','618850']
  const result=(await call(ids)).structuredContent
  assert.deepEqual(result.products.map(p=>p.tcgplayerProductId),ids.map(Number))
  assert.equal(peak,2)
  assert.equal(reads.length,7)
  assert.equal(new Set(reads.map(r=>r[0])).size,7)
  assert.deepEqual(reads[0],['pokemon-151',['517045','516654']])
  assert.ok(result.products.every(p=>p.source==='csv/'+p.edition && p.marketUsdCents===null))
  assert.ok(!result.comparisonPreview)
  const one=(await call(['https://tcgplayer.com/product/517045?q=private'])).structuredContent
  assert.equal(one.matches,1)
  assert.ok(!JSON.stringify(one).includes('private'))
  mode='missing'
  const partial=(await call(['517045','630870','1','551458'])).structuredContent
  assert.deepEqual(partial.missingProductIds,[517045,1])
  assert.deepEqual(partial.unresolvedProductIds,[1])
  assert.deepEqual(partial.products.map(p=>p.tcgplayerProductId),[630870,551458])
  assert.ok(!partial.comparisonPreview)
  for(mode of ['swap','rollover','down']){
    const r=await call(ids)
    assert.ok(r.isError && !r.structuredContent,mode)
    assert.ok(!JSON.stringify(r).includes('private'))
  }
})

test('a failed auto batch does not replace the previous verified cache entry',async t=>{
  const checkedUTC=new Date().toISOString().slice(0,10)
  let cents=50
  const server=publicServer(()=>assert.fail('expected a cached result'),async (edition,ids)=>{
    if(edition==='mtg-final-fantasy') throw Error('unavailable')
    return {source:'csv',checkedUTC,matches:1,products:[{tcgplayerProductId:Number(ids[0]),marketUsdCents:cents}]}
  })
  const client=new Client({name:'cache',version:'1'})
  const [a,b]=InMemoryTransport.createLinkedPair()
  await Promise.all([server.connect(a),client.connect(b)])
  t.after(async()=>{await client.close();await server.close()})
  const batch=values=>client.callTool({name:'lookupPublicCards',arguments:{edition:'auto',values}})
  assert.equal((await batch(['517045'])).structuredContent.matches,1)
  cents=100
  assert.ok((await batch(['517045','630870'])).isError)
  const cached=await client.callTool({name:'lookupPublicCard',arguments:{edition:'pokemon-151',by:'product',value:'517045'}})
  assert.equal(cached.structuredContent.products[0].marketUsdCents,50)
})

test('edition filter precedes pagination and pair selection',()=>{
  const q={by:'name',value:'Token',edition:'mtg-foundations'}
  const first=discover(q), seen=[]
  for(let page=1;page;){
    const data=discover({...q,page})
    seen.push(...data.candidates)
    page=data.nextPage
  }
  assert.ok(first.matches>10)
  assert.equal(new Set(seen.map(row=>row.tcgplayerProductId)).size,first.setCounts[q.edition])
  assert.ok(seen.every(row=>row.edition===q.edition))
  const pair=discover({by:'number',value:'MST001',edition:'fab-part-the-mistveil'})
  assert.deepEqual(pair.comparisonLookup.values.sort(),['543928','551458'])
  assert.throws(()=>discover({...q,edition:'other'}))
  assert.throws(()=>discover({...q,by:'card'}))
})

test('automatic batches keep all IDs in order for local full catalog checks on a miss',async t=>{
  const reads=[]
  const server=publicServer(undefined,async (edition,ids)=>{
    reads.push(edition)
    return {source:'feed',checkedUTC:'2026-12-30',matches:ids.length,missingProductIds:[],
      products:ids.map(id=>({tcgplayerProductId:Number(id),marketUsdCents:null}))}
  })
  const [a,b]=InMemoryTransport.createLinkedPair()
  const client=new Client({name:'recovery-test',version:'1'})
  await server.connect(b)
  await client.connect(a)
  t.after(async()=>{await client.close();await server.close()})
  const call=values=>client.callTool({name:'lookupPublicCards',arguments:{edition:'auto',values}})
  for(const ids of [['724662'],['724662','517045'],['517045','724662','630870'],Array.from({length:10},(_,i)=>String(900000000+i))]){
    const result=await call(ids.map(id=>'https://tcgplayer.com/product/'+id+'?private=secret'))
    assert.ok(!JSON.stringify(result).includes('secret'))
    const data=result.structuredContent
    assert.equal(data.comparisonPreview,undefined)
    assert.deepEqual(JSON.parse(result.content[0].text),data)
    assert.deepEqual(data.fullCatalog.productIds,ids.map(Number))
    assert.equal(data.fullCatalog.signup,ids.length<=2?'https://api.pull-price.com/try?via=github&product='+ids.join('&compare=')+'#selected-api':'https://api.pull-price.com/signup?via=github')
    assert.equal(data.fullCatalog.prices,'python3 pullprice.py '+ids.join(' '))
    assert.equal(data.fullCatalog.history,'python3 pullprice.py --history 30 --observed-only '+ids.join(' '))
    assert.equal(data.fullCatalog.nodeHistory,"node history-report.mjs "+ids.join(" "))
  }
  assert.equal(reads.length,3)
  assert.equal((await call(['517045','630870'])).structuredContent.fullCatalog,undefined)
  for(const edition of ['auto','pokemon-151']){
    const ids=edition==='auto'?['630870','517045','551458','516654']:['517045','516654','517044']
    const values=ids.map(id=>'https://tcgplayer.com/product/'+id+'?private=hidden')
    const r=await client.callTool({name:'lookupPublicCards',arguments:{edition,values}})
    const data=r.structuredContent
    assert.deepEqual(data.missingProductIds,[])
    assert.deepEqual(JSON.parse(r.content[0].text),data)
    assert.deepEqual(data.fullCatalog.productIds,ids.map(Number))
    assert.equal(data.fullCatalog.history,'python3 pullprice.py --history 30 --observed-only '+ids.join(' '))
    assert.equal(data.fullCatalog.nodeHistory,"node history-report.mjs "+ids.join(" "))
    assert.equal(data.fullCatalog.estimate,'https://api.pull-price.com/v1/estimate?products='+ids.length+'&refreshes=1&days=30')
    assert.equal(data.fullCatalog.signup,'https://api.pull-price.com/signup?via=github')
    assert.doesNotMatch(JSON.stringify(r),/hidden|compare=/)
  }
})

test('short named Pokémon numbers suggest all eligible printings without quoting',()=>{
  for(const value of ['Dodrio #85','Dodrio 85','Dodrio #085']){
    const r=discover({by:'name',value})
    assert.equal(r.matches,0)
    assert.deepEqual(r.candidates,[])
    assert.deepEqual(r.numberSuggestions.map(c=>c.tcgplayerProductId),[565454,516654])
    assert.ok(!r.comparisonLookup && !r.comparisonPreview)
    assert.ok(r.numberSuggestions.every(c=>!('marketUsdCents' in c)))
  }
  for(const value of ['Dodrio #0085','Dodrio #85/999','Nuu #1','Charizard #085'])
    assert.ok(!discover({by:'name',value}).numberSuggestions)
  assert.ok(!discover({by:'number',value:'85',edition:'pokemon-151'}).numberSuggestions)
  assert.ok(!discover({by:'name',value:'Dodrio #85',edition:'pokemon-scarlet-violet'}).numberSuggestions)
  assert.equal(discover({by:'name',value:'Charizard #199'}).numberSuggestions[0].tcgplayerProductId,517045)
})

test('a live short number miss never fetches a suggestion on its own',async t=>{
  let n=0
  const call=await connect(t,async()=>{n++;return {matches:0,products:[]}})
  const result=(await call({by:'name',value:'Dodrio #85'})).structuredContent
  assert.deepEqual(result.products,[])
  assert.deepEqual(result.numberSuggestions.map(c=>c.lookup),[{edition:'pokemon-151',by:'product',value:'516654'}])
  assert.equal(n,1)
})

test('overlapping automatic selections share only identical outstanding set reads',async()=>{
  const reads=[]
  const day='2026-12-30'
  let clock=Date.parse(day)
  const get=sessionLookup(async()=>{throw Error('not cached')},()=>clock,(edition,ids)=>new Promise((resolve,reject)=>{
    reads.push({resolve:cents=>resolve({source:edition,checkedUTC:day,matches:ids.length,
      products:ids.map(id=>({tcgplayerProductId:Number(id),marketUsdCents:cents}))}),reject})
  }))
  const edition='pokemon-151',ids=['517045','516654'],a=[],b=[]
  const first=get.batch(edition,ids,a),second=get.batch(edition,[...ids],b)
  await Promise.resolve()
  assert.equal(reads.length,1)
  reads[0].resolve(100)
  const [left,right]=await Promise.all([first,second])
  assert.deepEqual(left,right)
  left.products[0].marketUsdCents=999
  assert.equal(right.products[0].marketUsdCents,100)
  const args={edition,by:'product',value:ids[0]}
  await assert.rejects(get(args),/not cached/)
  b[0]()
  assert.equal((await get(args)).products[0].marketUsdCents,100)
  const fresh=get.batch(edition,ids,[])
  const reversed=get.batch(edition,[...ids].reverse(),[])
  const other=get.batch('mtg-foundations',ids,[])
  clock+=86400000
  const tomorrow=get.batch(edition,ids,[])
  await Promise.resolve()
  assert.equal(reads.length,5)
  for(const read of reads.slice(1))read.resolve(200)
  await Promise.all([fresh,reversed,other,tomorrow])
})

test('shared failures clear immediately and a newer direct batch wins over delayed commits',async()=>{
  const day='2026-12-30',edition='pokemon-151',ids=['517045']
  const reads=[]
  const get=sessionLookup(async()=>{throw Error('expected cached')},()=>Date.parse(day),()=>new Promise((resolve,reject)=>{
    reads.push({resolve:cents=>resolve({source:edition,checkedUTC:day,matches:1,
      products:[{tcgplayerProductId:517045,marketUsdCents:cents}]}),reject})
  }))
  const pair=Promise.allSettled([get.batch(edition,ids,[]),get.batch(edition,ids,[])])
  await Promise.resolve()
  assert.equal(reads.length,1)
  reads[0].reject(Error('unavailable'))
  assert.deepEqual((await pair).map(x=>x.status),['rejected','rejected'])
  const staged=[]
  const retry=get.batch(edition,ids,staged)
  await Promise.resolve()
  const explicit=get.batch(edition,ids)
  await Promise.resolve()
  reads[2].resolve(250)
  await explicit
  reads[1].resolve(125)
  await retry
  staged[0]()
  assert.equal((await get({edition,by:'product',value:ids[0]})).products[0].marketUsdCents,250)
})

test('catalog titles require the full set, number, variant and finish without a fallback guess',()=>{
  const cloud='Cloud, Midgar Mercenary 10 · FINAL FANTASY price history | PullPrice'
  const energy='Water Energy (Prize Pack Series 2) · TCGplayer #492723 · Prize Pack Series Cards price | PullPrice'
  const nuu='Nuu, Alluring Desire (Marvel) MST001 · Cold Foil · Part the Mistveil price history | PullPrice'
  const search=(value,edition)=>discover({by:'name',value,edition})
  for(const [title,id] of [[cloud,630870],[energy,492723],[nuu,543928]]){
    assert.deepEqual(search(title).candidates,discover({by:'product',value:String(id)}).candidates)
    assert.equal(search(title,'pokemon-151').matches,0)
    assert.throws(()=>discover({by:'name',value:title,page:2}))
  }
  for(const title of [cloud.replace('FINAL FANTASY','Foundations'),cloud.replace('10','010'),
    nuu.replace('Cold Foil','Normal'),nuu.replace(' (Marvel)',''),energy.replace('492723','492722'),
    energy.replace(' · TCGplayer #492723',''),cloud.replace('price history','sale')]){
    const r=search(title)
    assert.equal(r.matches,0)
    assert.equal(r.numberSuggestions,undefined)
    assert.equal(r.comparisonLookup,undefined)
  }
})

test('MCP discovers a Pokémon card by browser title locally and offers the matching live lookup',async t=>{
  const server=publicServer(async()=>{throw Error('unexpected network read')})
  const client=new Client({name:'titles',version:'1'})
  const [a,b]=InMemoryTransport.createLinkedPair()
  await Promise.all([server.connect(a),client.connect(b)])
  t.after(async()=>{await client.close();await server.close()})
  const value='Charizard ex - 199/165 · SV: Scarlet & Violet 151 price history | PullPrice'
  const result=await client.callTool({name:'discoverPublicCard',arguments:{by:'name',value}})
  assert.deepEqual(result.structuredContent.candidates[0].lookup,{edition:'pokemon-151',by:'product',value:'517045'})
  assert.equal(result.structuredContent.matches,1)
  assert.equal(result.structuredContent.candidates[0].price,undefined)
})

test('live multi-game batches keep page sources and bind the whole selection to watch commands',async t=>{
  const server=publicServer()
  const client=new Client({name:'catalog-links',version:'1'})
  const [a,b]=InMemoryTransport.createLinkedPair()
  await Promise.all([server.connect(a),client.connect(b)])
  t.after(async()=>{await client.close();await server.close()})
  const urls=Array.from({length:10},(_,i)=>'https://pull-price.com/cards/'+(i%2?'yugioh':'onepiece')+'/abc/card-'+i)
  const prop=(name,value)=>({'@type':'PropertyValue',name,value})
  const day=new Date().toISOString().slice(0,10)
  let related=false
  t.mock.method(globalThis,'fetch',async url=>{
    const i=urls.indexOf(url)
    assert.ok(i>=0)
    const product={'@type':'Product',name:'Card '+i,url,'@id':url+'#card',
      identifier:[prop('TCGplayer product ID',String(900000000+i)),prop('PullPrice card ID','77946dc2-4d7c-4b7d-8b11-e3a1ce36c31'+i)],
      additionalProperty:[prop('Set','Test'),prop('Collector number','00'+i),prop('Headline printing','Foil'),
        prop('TCGplayer '+(i===1?'low listing (ask)':'market price')+' on '+day,'$12.34')],
      ...(related&&i===9?{isRelatedTo:{}}:{})}
    return new Response('<link rel="canonical" href="'+url+'"><script type="application/ld+json">'+JSON.stringify(product)+'</script>',{headers:{'content-type':'text/html'}})
  })
  const run=async includeMarket=>(await client.callTool({name:'resolvePublicCardLinks',arguments:{urls,includeMarket}})).structuredContent
  const plain=await run(false)
  assert.ok(plain.cards.every(c=>!c.market))
  const data=await run(true)
  assert.deepEqual(data.cards.map(c=>c.market.source),urls)
  assert.deepEqual(data.cards.map(c=>c.market.marketUsdCents),urls.map((_,i)=>i===1?null:1234))
  assert.equal(data.apiWatch.signup,'https://api.pull-price.com/signup?via=github')
  assert.equal(data.apiWatch.history.split(' ').length,15)
  assert.equal(data.comparisonPreview,undefined)
  related=true
  const incomplete=await run(true)
  assert.equal(incomplete.apiWatch,undefined)
  assert.equal(incomplete.cards[9].market.marketUsdCents,null)
})
