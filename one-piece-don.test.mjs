import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {spawnSync} from 'node:child_process'
import {fileURLToPath} from 'node:url'
import {findDon,compareDon,donInventory} from './one-piece-don.mjs'
const read=f=>readFileSync(new URL(f,import.meta.url),'utf8')
const rows=JSON.parse(read('one-piece-don-2026-12-30.json'))
const ids=[677560,655898]

test('all 243 exact IDs preserve release and identity, including the two without a quote',()=>{
 assert.equal(new Set(rows.map(r=>r[0])).size,243)
 assert.equal(new Set(rows.map(r=>r[1])).size,24)
 assert.equal(new Set(rows.filter(r=>r[4]).map(r=>r[4])).size,241)
 for(const [id,set,name,slug,uid,finish] of rows){
  const {matches,cards:[c]}=findDon('#'+id)
  assert.equal(matches,1)
  assert.deepEqual([c.productId,c.release,c.name,c.cardId,c.printing,c.number],[id,set,name,uid,finish,null])
  if([561656,619595].includes(id)){
   assert.deepEqual([c.url,c.cardId,c.printing,c.preview],[null,null,null,null])
   assert.throws(()=>compareDon([id]))
  }else{
   assert.match(uid,/^[0-9a-f-]{36}$/)
   assert.ok(['Foil','Normal'].includes(finish))
   assert.equal(c.url,'https://pull-price.com/cards/onepiece/'+set+'/'+slug)
   assert.equal(compareDon([id]).preview,'https://api.pull-price.com/try?via=github&product='+id)
  }
 }
})

test('shared Nami titles never imply a selection, and ordered comparisons keep both IDs',()=>{
 const results=findDon('nami')
 assert.equal(results.matches,5)
 assert.equal(results.preview,undefined)
 assert.deepEqual(results.cards.filter(c=>c.name==='DON!! Card (Nami)').map(c=>c.productId),ids)
 assert.equal(findDon('2024').cards.some(c=>c.productId===619595),true)
 assert.equal(findDon('op-01').matches,rows.filter(r=>r[1]==='OP-01').length)
 assert.equal(findDon('67756').matches,0)
 assert.equal(findDon('World Final').matches,2)
 for(const value of [null,1,'','!!!','x'.repeat(81)])assert.throws(()=>findDon(value))
 const pair=compareDon(ids.toReversed())
 assert.deepEqual(pair.cards.map(c=>c.release),['PRB-02','EB-03'])
 assert.equal(pair.preview,'https://api.pull-price.com/try?via=github&product=655898&compare=677560')
 assert.equal(pair.inventory,'node one-piece-don.mjs --inventory 655898 677560')
})

test('unknown, unsupported, repeated and malformed selections fail before any public reads',async t=>{
 const f=t.mock.method(globalThis,'fetch',()=>{throw Error()})
 for(const values of [[],[1],[677560,561656],[619595],[655898,655898],[655898,677560,456059],['655898'],[527024],[null]])
  await assert.rejects(donInventory(values))
 assert.equal(f.mock.callCount(),0)
})

test('every exported row needs the same UUID, product ID, absent collector number and finish',async t=>{
 const pair=compareDon(ids).cards
 const prop=(name,value)=>({'@type':'PropertyValue',name,value})
 let patch={}
 t.mock.method(globalThis,'fetch',async url=>{
  const card=pair.find(c=>c.url===url)
  const c={...card,...patch}
  const p={'@type':'Product',name:c.name,url,'@id':url+'#card',
   identifier:[prop('TCGplayer product ID',String(c.productId)),prop('PullPrice card ID',c.cardId)],
   additionalProperty:[prop('Set',c.release),prop('Headline printing',c.printing),
   ...(c.number?[prop('Collector number',c.number)]:[])]}
  return new Response('<link rel="canonical" href="'+url+'"><script type="application/ld+json">'+JSON.stringify(p)+'</script>',{headers:{'content-type':'text/html'}})
 })
 assert.deepEqual(await donInventory(ids),pair.map(({cardId,productId,printing})=>({productId,cardId,printing,game:'onepiece',quantity:1})))
 for(patch of [{cardId:pair[1].cardId},{productId:655898},{printing:'Normal'},{number:'OP01-016'}])
  await assert.rejects(donInventory([677560]))
})

test('CLI keeps data separate from diagnostics, and the Nami CSV only contains recorded days',()=>{
 const run=(...args)=>spawnSync(process.execPath,[fileURLToPath(new URL('./one-piece-don.mjs',import.meta.url)),...args],{encoding:'utf8'})
 const result=run('--compare',...ids.map(String))
 assert.equal(result.status,0)
 assert.deepEqual(JSON.parse(result.stdout),compareDon(ids))
 const bad=run('--inventory','677560','619595')
 assert.equal(bad.status,1)
 assert.equal(bad.stdout,'')
 const lines=read('snapshots/nami-don-2026-12-30.csv').trim().split('\n').slice(1)
 assert.equal(lines.length,6)
 for(const [i,c] of compareDon(ids).cards.entries()){
   const entries=lines.filter(s=>s.startsWith(c.cardId+',Foil,30,0,ok,'))
   assert.deepEqual(entries.map(x=>x.split(',')[5]),['2026-12-28','2026-12-29','2026-12-30'])
   assert.ok(entries.every(x=>x.split(',')[6]==='1'))
   assert.equal(entries.at(-1).split(',')[7],i?'6.42':'2.14')
 }
})

test('existing inventory files survive an attempted export',async()=>{
 const {mkdtempSync,writeFileSync,unlinkSync,rmdirSync}=await import('node:fs')
 const {tmpdir}=await import('node:os')
 const {join}=await import('node:path')
 const dir=mkdtempSync(join(tmpdir(),'don-inventory-'))
 const file=join(dir,'nami.json')
 try{
  writeFileSync(file,'untouched',{flag:'wx'})
  const r=spawnSync(process.execPath,[fileURLToPath(new URL('./one-piece-don.mjs',import.meta.url)),'--inventory','677560','--save',file],{encoding:'utf8',timeout:2000})
  assert.equal(r.status,1)
  assert.equal(r.stdout,'')
  assert.equal(readFileSync(file,'utf8'),'untouched')
 }finally{unlinkSync(file);rmdirSync(dir)}
})
