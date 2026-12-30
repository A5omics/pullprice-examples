import {test} from 'node:test'
import assert from 'node:assert/strict'
import {joinHistory,createCatalogJoin,checkCatalog,previewCatalog,joinSelected} from './join.mjs'

const select = (productId,subTypeName='Normal') => ({productId,subTypeName})
const card = (id,extra={}) => ({
  game:'magic',tcgplayerProductId:id,printing:null,history:[],market:{currency:'USD',price:null},...extra
})
const batch = (data,missing=[]) => Response.json({currency:'USD',lane:'raw',days:30,data,missing},
  {headers:{etag:'"v1"'}})
const retailReference={currency:'USD',basis:'retail',asOf:'2026-12-28',prices:[
  {source:'cardkingdom',finish:'nonfoil',price:0.39},
  {source:'cardkingdom',finish:'foil',price:10.99},
  {source:'manapool',finish:'foil',price:6.50}
]}
const points=[{date:'2026-12-20',avg:4,observed:true}]

test('one request per pair, conditional refresh reapplies finishes without sending local fields',async t=>{
  const calls=[]
  t.mock.method(globalThis,'fetch',async (url,{headers})=>{
    assert.match(url,/\/history\?tcgplayer_ids=2,1&days=90$/)
    assert.ok(!url.includes('private'))
    calls.push(headers['If-None-Match'])
    return calls.length===1?batch([card(1,{retailReference}),card(2,{retailReference})]):
      new Response(null,{status:304,headers:{etag:'"v1"'}})
  })
  const join=createCatalogJoin('test')
  const rows=[{...select(2),comment:'private'},select(1,'Foil'),select(1,'Foil')]
  const first=await join('tcgcsv','magic',rows,90)
  assert.deepEqual(first.map(r=>r.index),[0,1,2])
  assert.deepEqual(first.map(r=>r.retailReference.prices.length),[1,2,2])
  for(const r of first) {
    assert.equal(r.market.price,null)
    assert.equal(r.status,'retail_only')
    assert.deepEqual([r.days,r.requestedDays,r.windowLimited],[30,90,true])
  }
  first[1].retailReference.prices[0].price=999
  assert.equal(first[2].retailReference.prices[0].price,10.99)
  const second=await join('tcgcsv','magic',[select(2,'Foil'),select(1)],90)
  assert.deepEqual(second.map(r=>r.retailReference.prices.map(p=>p.price)),[[10.99,6.5],[0.39]])
  assert.deepEqual(calls,[undefined,'"v1"'])
})
test('history survives a missing current quote only for the right printing',async t=>{
  t.mock.method(globalThis,'fetch',async()=>batch([card(2,{printing:'Foil',history:points})],[3]))
  const rows=await joinHistory('tcgcsv','magic',[select(2,'Foil'),select(2),select(3)],30,'test')
  assert.deepEqual(rows.map(r=>r.status),['no_quote','check_printing','unknown_product'])
  assert.deepEqual(rows.map(r=>r.points.length),[1,0,0])
  assert.equal(rows[2].windowLimited,false)
})
test('no historical quote leaks across products, games or finishes',async t=>{
  const referenceQuote={productId:1,printing:'Normal',price:4}
  t.mock.method(globalThis,'fetch',async()=>batch([card(1,{referenceQuote}),card(2,{referenceQuote})]))
  const rows=[select(1),select(1,'Foil'),select(2)]
  const join=createCatalogJoin('test')
  const r=await join('tcgcsv','magic',rows)
  assert.equal(r[0].referenceQuote.price,4)
  assert.equal(r[0].market.price,null)
  for(const row of r.slice(1)){
    assert.equal(row.status,'check_printing')
    assert.equal(row.referenceQuote,undefined)
  }
  for(const row of await join('tcgcsv','pokemon',rows)){
    assert.equal(row.status,'game_mismatch')
    assert.equal(row.referenceQuote,undefined)
  }
})
test('do not infer an unlabeled EUR trend or use a foil reference for another finish',async t=>{
  const regionalQuote={price:2,currency:'EUR'}
  t.mock.method(globalThis,'fetch',async()=>batch([card(1,{regionalQuote}),
    card(2,{regionalQuote:{...regionalQuote,finish:'foil'}})]))
  const rows=await joinHistory('tcgcsv','magic',[select(1),select(2,'Foil'),select(2,'Holofoil')],30,'test')
  assert.deepEqual(rows.map(r=>r.status),['check_printing','regional_only','check_printing'])
  assert.equal(rows[1].regionalQuote.currency,'EUR')
  assert.equal(rows[1].market.price,null)
})
test('invalid IDs stay local, even when an array stringifies to a numeric ID',async t=>{
  const fetch=t.mock.method(globalThis,'fetch',()=>assert.fail())
  const r=await joinHistory('tcgcsv','magic',[select([1]),select('01'),{},select(null)])
  assert.ok(r.every(x=>x.status==='missing_id'))
  await assert.rejects(joinHistory('lorcast','magic',[]))
  await assert.rejects(joinHistory('tcgcsv','magic',[],0))
  assert.equal(fetch.mock.callCount(),0)
})
test('Lorcast uses headline printing and keeps independent results per input',async t=>{
  t.mock.method(globalThis,'fetch',async()=>batch([card(4,{game:'lorcana-tcg',history:points,
    printing:'Holofoil',market:{price:4,currency:'USD'}})]))
  const [a,b]=await joinHistory('lorcast','lorcana-tcg',[{tcgplayer_id:4},{tcgplayer_id:'4'}],30,'test')
  assert.equal(a.status,'quoted')
  assert.equal(a.printing,'Holofoil')
  a.points[0].usd=999
  assert.equal(b.points[0].usd,4)
})

test('offline plan agrees with a single live batch and skips unusable rows',async t=>{
  const calls=[]
  t.mock.method(globalThis,'fetch',async url=>{
    calls.push(url)
    return batch([card(1),card(2)])
  })
  const rows=[select(1),select(2),select(3,'  '),select(1,'Foil'),{},select(1,null)]
  const plan=checkCatalog('tcgcsv','magic',rows)
  assert.deepEqual(plan,{source:'tcgcsv',game:'magic',rows:6,ready:3,distinctProducts:2,
    reusedRows:1,planLookup:false,issues:[{index:2,status:'check_printing'},
    {index:4,status:'missing_id'},{index:5,status:'check_printing'}]})
  assert.equal(calls.length,0)
  const result=await joinHistory('tcgcsv','magic',rows,30,'test')
  assert.equal(calls.length,1)
  assert.match(calls[0],/history\?tcgplayer_ids=1,2&days=30$/)
  for (const {index,status} of plan.issues) {
    assert.deepEqual(result[index],{index,status,tcgplayerProductId:rows[index].productId??null,points:[]})
  }
})
test('all invalid rows need no key and Lorcast needs no finish',async t=>{
  t.mock.method(globalThis,'fetch',()=>assert.fail('unexpected request'))
  const result=await joinHistory('tcgcsv','magic',[select(3,42),{productId:5},null],30,'')
  assert.deepEqual(result.map(r=>r.status),['check_printing','check_printing','missing_id'])
  const p=checkCatalog('lorcast','lorcana-tcg',[1,2,3,'3'].map(tcgplayer_id=>({tcgplayer_id})))
  assert.equal(p.planLookup,true)
  assert.equal(p.ready,4)
  assert.equal(p.distinctProducts,3)
})

test('command checks a cached file without credentials and rejects misspelled flags',async()=>{
  const {spawnSync}=await import('node:child_process')
  const run=flag=>spawnSync(process.execPath,['join.mjs','tcgcsv','magic','catalog-finishes.json',flag],
    {cwd:new URL('.',import.meta.url),encoding:'utf8',env:{}})
  const ok=run('--check')
  assert.equal(ok.status,0,ok.stderr)
  assert.deepEqual(JSON.parse(ok.stdout),{source:'tcgcsv',game:'magic',rows:3,ready:3,
    distinctProducts:2,reusedRows:1,planLookup:false,issues:[]})
  assert.match(run('--chek').stderr,/Use --check or --preview/)
})

test('a cached store reference ages at UTC midnight without changing asOf or price',async t=>{
  const cached=batch([card(1,{retailReference})])
  let now=Date.parse('2026-12-30T23:59:59.999Z')
  t.mock.method(Date,'now',()=>now)
  let count=0
  t.mock.method(globalThis,'fetch',async(url,{headers})=>{
    if(!count++)return cached
    assert.equal(headers['If-None-Match'],'"v1"')
    return new Response(null,{status:304,headers:{etag:'"v1"'}})
  })
  const join=createCatalogJoin('test')
  const rows=[select(1,'Foil'),select(1,'Holofoil')]
  const [a,wrong]=await join('tcgcsv','magic',rows)
  assert.deepEqual(a.retailFreshness,{checkedUTC:'2026-12-30',ageDays:2,reviewRequired:false})
  assert.ok(!wrong.retailFreshness && !wrong.retailReference)
  now++
  const [b]=await join('tcgcsv','magic',rows)
  assert.deepEqual(b.retailFreshness,{checkedUTC:'2026-12-31',ageDays:3,reviewRequired:true})
  assert.deepEqual(b.retailReference,a.retailReference)
  assert.equal(b.market.price,null)
  assert.equal(count,2)
})

test('same day store quotes start at zero and future store dates stop the import',async t=>{
  let now=Date.parse('2026-12-28T08:00:00Z')
  t.mock.method(Date,'now',()=>now)
  t.mock.method(globalThis,'fetch',async()=>batch([card(1,{retailReference})]))
  const [r]=await joinHistory('tcgcsv','magic',[select(1)],30,'test')
  assert.deepEqual(r.retailFreshness,{checkedUTC:'2026-12-28',ageDays:0,reviewRequired:false})
  now-=86400000
  await assert.rejects(joinHistory('tcgcsv','magic',[select(1)],30,'test'),/ahead/)
})

test('preview is offline, ignores private fields and preserves selected order',t=>{
  t.mock.method(globalThis,'fetch',()=>assert.fail('offline'))
  const rows=[select(1),select(2,'Foil'),select(2),select(3),select(4,' '),{productId:'7&compare=8'}]
  rows[1].notes='private'
  const run=indexes=>previewCatalog('tcgcsv','magic',rows,indexes)
  const p=run([2,0])
  assert.equal(p.preview,'https://api.pull-price.com/try?via=github&product=2&compare=1')
  assert.equal(p.signup,p.preview+'#selected-api')
  assert.doesNotMatch(JSON.stringify(p),/private|Foil/)
  assert.equal(run([1,2]).distinctProducts,1)
  assert.equal(run([1,2]).preview,'https://api.pull-price.com/try?via=github&product=2')
  assert.throws(()=>run([]),/indexes/)
  for(const bad of [[0,1,2],[-1],[6],[1.5],[4],[0,5],['1']])assert.throws(()=>run(bad))
  assert.throws(()=>previewCatalog('tcgcsv','magic',[]),/No eligible/)
  const lor=previewCatalog('lorcast','lorcana-tcg',[{tcgplayer_id:'510153'}])
  assert.equal(lor.preview,'https://api.pull-price.com/try?via=github&product=510153')
})

test('CLI offers safe recovery without credentials and never prints a partial preview',async()=>{
  const {spawnSync}=await import('node:child_process')
  const run=(...args)=>spawnSync(process.execPath,['join.mjs','tcgcsv','magic','catalog-finishes.json',...args],
    {cwd:new URL('.',import.meta.url),encoding:'utf8',env:{}})
  const missing=run()
  assert.equal(missing.status,1)
  assert.equal(missing.stdout,'')
  assert.match(missing.stderr,/--preview/)
  assert.doesNotMatch(missing.stderr,/107019|189034|file:|\.mjs:/)
  assert.equal(JSON.parse(run('--preview').stdout).preview,'https://api.pull-price.com/try?via=github&product=107019&compare=189034')
  assert.equal(JSON.parse(run('--preview','2','0').stdout).preview,'https://api.pull-price.com/try?via=github&product=189034&compare=107019')
  for(const args of [['--preview','0','3'],['--preview','1e0'],['--preview','-1'],['--check','0']]){
    const r=run(...args)
    assert.equal(r.status,1)
    assert.equal(r.stdout,'')
    assert.doesNotMatch(r.stderr,/107019|189034|file:/)
  }
})

test('selected imports only request previewed IDs and preserve original indexes and finishes',async t=>{
  const rows=[select(1),select(333),select(2,'Foil'),select(2),select(444)]
  const calls=[]
  t.mock.method(globalThis,'fetch',async url=>{
    calls.push(url)
    return batch((calls.length===1?[2,1]:[2]).map(id=>card(id,{retailReference})))
  })
  const run=async indexes=>{
    const p=previewCatalog('tcgcsv','magic',rows,indexes)
    assert.equal(p.selectedRows,2)
    return joinSelected('tcgcsv','magic',rows,p.selection,30,'test')
  }
  const pair=await run([2,0])
  assert.deepEqual(pair.map(x=>[x.index,x.tcgplayerProductId]),[[2,2],[0,1]])
  const one=await run([3,2])
  assert.deepEqual(one.map(x=>[x.index,x.retailReference.prices.length]),[[3,1],[2,2]])
  assert.equal(calls.length,2)
  assert.match(calls[0],/history\?tcgplayer_ids=2,1&days=30$/)
  assert.match(calls[1],/history\?tcgplayer_ids=2&days=30$/)
})

test('selection rejects changed product, finish, game, order or invalid input before API use',async t=>{
  let reads=0
  t.mock.method(globalThis,'fetch',async()=>{reads++;throw Error('unexpected')})
  const rows=[select(1),select(2)]
  const {selection}=previewCatalog('tcgcsv','magic',rows,[1,0])
  for(const [game,data,value] of [['magic',rows.slice().reverse(),selection],
    ['magic',[select(1),select(2,'Foil')],selection],['pokemon',rows,selection],
    ['magic',rows,selection.replace('1,0','0,1')],['magic',rows,''],['magic',rows,null]]){
    await assert.rejects(joinSelected('tcgcsv',game,data,value,30,'test'),/selection/)
  }
  assert.equal(reads,0)
})

test('implicit selection skips invalid rows and never expands after a file edit',async t=>{
  const rows=[{}, {tcgplayer_id:'1',note:'secret'}]
  const p=previewCatalog('lorcast','lorcana-tcg',rows)
  assert.equal(p.selectedRows,1)
  assert.ok(!JSON.stringify(p).includes('secret'))
  let calls=0
  t.mock.method(globalThis,'fetch',async()=>{calls++;return batch([card(1,{game:'lorcana-tcg'})])})
  const run=()=>joinSelected('lorcast','lorcana-tcg',rows,p.selection,30,'test')
  rows[1].note='changed'
  assert.deepEqual((await run()).map(x=>x.index),[1])
  rows.push({tcgplayer_id:2})
  await assert.rejects(run(),/selection changed/)
  assert.equal(calls,1)
})

test('published CLI selection is reproducible and rejects edits without falling back to the file',async()=>{
  const {spawnSync}=await import('node:child_process')
  const {readFileSync}=await import('node:fs')
  const cwd=new URL('.',import.meta.url)
  const run=(...args)=>spawnSync(process.execPath,['join.mjs','tcgcsv','magic','catalog-finishes.json',...args],
    {cwd,encoding:'utf8',env:{}})
  const plan=JSON.parse(run('--preview','2','0').stdout)
  assert.ok(readFileSync(new URL('integrations.md',cwd),'utf8').includes('--selected '+plan.selection))
  for(const args of [[],[plan.selection],[plan.selection,'1']]){
    const r=run('--selected',...args)
    assert.equal(r.status,1)
    assert.equal(r.stdout,'')
    assert.match(r.stderr,/selection|PULLPRICE_KEY/)
  }
})
