import {test} from 'node:test'
import assert from 'node:assert/strict'
import {byTitle,titleQuery} from './title.mjs'
const title='Zombie (0019) // Goblin Double-Sided Token'
const args=[title,'--game','magic','--set','cmm-23020','--number','19 // 27']
const card={name:title,game:'magic',set:{code:'cmm-23020'},collectorNumber:'19 // 27',id:'good',tcgplayerProductId:42}
const page={page:1,nextPage:2,total:9,limit:5,data:[card,{...card,id:'other',name:'Zombie'}, {...card,id:'wrong',collectorNumber:'19'}, {...card,id:'second'}]}
test('long names, punctuation and split cards stay inside the search budget',()=>{
 assert.equal(titleQuery('Goro*'),'Goro')
 assert.equal(titleQuery('Millennium Falcon - Get Out And Push (Hyperspace Foil)'),'Millennium Falcon Get Out And Push')
 assert.equal(titleQuery(title),'Zombie 0019 Goblin Double Sided Token')
})
test('preserve multiple exact printings and pagination without quoting',async()=>{
 const result=await byTitle(async(name,q)=>{
   assert.equal(name,'searchCards')
   assert.equal(q.collector_number,'19 // 27')
   return page
 },args)
 assert.deepEqual(result.data.map(c=>c.id),['good','second'])
 assert.equal(result.nextPage,2)
 assert.equal(result.candidateTotal,9)
 const empty=await byTitle(async()=>({...page,data:page.data.slice(1,3)}),args)
 assert.equal(empty.status,'no_exact_title_on_page')
 assert.ok(empty.moreCandidates)
})
test('reject mismatched title and number before quote or history',async()=>{
 for(const id of ['other','wrong']) for(const extra of [[],['--days','30']]){
   let count=0
   await assert.rejects(byTitle(async()=>{count++;return page},[...args,'--id',id,...extra]),/Choose a listed/)
   assert.equal(count,1)
 }
})
test('only confirmed exact match proceeds to quote',async()=>{
 const result=await byTitle(async(name,q)=>{
   if(name==='searchCards')return page
   assert.equal(name,'getCurrentQuotes')
   assert.deepEqual(q.tcgplayer_ids,[42])
   return {data:[{...card,setCode:card.set.code,status:'quoted',price:2}]}
 },[...args,'--id','good'])
 assert.equal(result.quote.price,2)
})
test('reject unsafe inputs locally',async()=>{
 for(const s of ['pp_live_12345','https://example.com','john@example.org','abc\nxyz','Bearer xyz','SP','www.anything']){
   let calls=0
   await assert.rejects(byTitle(async()=>{calls++},[s,'--game','magic']))
   assert.equal(calls,0)
 }
})

test('extended numbers only admit literal matches across otherwise identical titles',async()=>{
 for (const number of ['WXDi-CP01-045[EN]','1/116 | 2BET','ESD04-005+','V-MB01/028EN_B','/99','BFA-076/*','ST2-011 (AxO)','G-BT08/Re:01EN']) {
   const selection=[...args.slice(0,-1),number]
   const search=async(name,q)=>{
     assert.equal(name,'searchCards')
     assert.equal(q.collector_number,number)
     assert.equal(q.set,'cmm-23020')
     return {...page,data:[{...card,collectorNumber:number},{...card,id:'wrong',collectorNumber:number+'A'}]}
   }
   const r=await byTitle(search,selection)
   assert.equal(r.numberFilter,'server')
   assert.deepEqual(r.data.map(c=>c.id),['good'])
   await assert.rejects(byTitle(search,[...selection,'--id','wrong']),/Choose a listed/)
 }
})

test('invalid numbers cannot widen a title search', async()=>{
 for(const value of ['','pp_live_1234','https://example.org','1\tR',' 4','+','A'.repeat(51),'04\n']){
   let count=0
   await assert.rejects(byTitle(async()=>{count++},[...args.slice(0,-1),value]))
   assert.equal(count,0)
 }
})

test('legacy download filters extended numbers locally and preserves page boundaries',async()=>{
 const number='ABC[EN]'
 const r=await byTitle(async(name,q)=>{
   assert.equal(name,'searchCards')
   assert.ok(!Object.hasOwn(q,'collector_number'))
   return {...page,data:[{...card,collectorNumber:number},card]}
 },[...args.slice(0,-1),number],true)
 assert.equal(r.numberFilter,'local')
 assert.deepEqual(r.data.map(c=>c.collectorNumber),[number])
 assert.equal(r.nextPage,2)
})
