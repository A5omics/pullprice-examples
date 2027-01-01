import {test} from 'node:test'
import assert from 'node:assert/strict'
import {run,summarize,benchmarkKey} from './benchmark.mjs'

test('groups by observed edge and cache state and separates errors from useful latency',()=>{
 const good=Array.from({length:20},(_,i)=>({colo:'LAX',kind:'quote',status:200,valid:true,cache:'HIT',ms:20-i,bytes:90}))
 const rows=summarize([...good,{...good[0],status:500,valid:false},{...good[0],valid:false},
   {...good[0],cache:'MISS'},{...good[0],colo:'MSP'}])
 assert.equal(rows.length,3)
 assert.deepEqual(rows.find(r=>r.group==='LAX/quote/HIT'),{group:'LAX/quote/HIT',n:22,errors:1,errorPct:4.55,unusable:2,ms50:10,ms95:19,bytes50:90,bytes95:90})
})
for(const mode of ['--quick','--full','--hobby'])test(mode+' sends bounded paired requests without recording keys or payloads',async()=>{
 const checks=[],paths=[]
 await run('local-only-secret',checks,mode,{request:async(url,opts)=>{
   const u=new URL(url)
   assert.equal(u.origin,'https://api.pull-price.com')
   assert.equal(opts.redirect,'error')
   assert.equal(opts.headers.authorization,'Bearer local-only-secret')
   paths.push(url)
   const ids=(u.searchParams.get('tcgplayer_ids')||'1').split(',').map(Number)
   const data=ids.map(tcgplayerProductId=>({tcgplayerProductId,name:u.searchParams.get('q'),price:9,status:'quoted',history:[{avg:1,observed:true}]}))
   return Response.json({data,extra:'response-only'},{headers:{'x-cache':paths.length%2?'MISS':'HIT','cf-ray':'a-LAX'}})
 },pause:async ms=>assert(ms>=325)})
 assert.equal(checks.length,mode==='--quick'?8:192)
 assert(checks.every(r=>r.valid))
 for(let i=0;i<paths.length;i+=2)assert.equal(paths[i],paths[i+1])
 assert.doesNotMatch(JSON.stringify(checks),/local-only-secret|response-only/)
})
test('rate limits stop the run immediately',async()=>{
 const checks=[]
 await assert.rejects(run('x',checks,'--full',{request:async()=>Response.json({},{status:429})}),/Rate limit/)
 assert.equal(checks.length,1)
 assert.equal(checks[0].status,429)
})
test('interrupted bodies count as network failures without leaking the exception',async()=>{
 const checks=[]
 const request=async()=>({status:200,arrayBuffer:async()=>{throw Error('private error')}})
 await assert.rejects(run('x',checks,'--quick',{request}),/Pause/)
 assert.equal(checks[0].status,0)
 assert.equal(summarize(checks)[0].errorPct,100)
 assert.doesNotMatch(JSON.stringify(checks),/private error/)
})
test('unauthorized requests stop immediately',async()=>{
 const checks=[]
 await assert.rejects(run('x',checks,'--quick',{request:async()=>new Response(null,{status:401})}),/API key/)
 assert.equal(checks.length,1)
})

test('uses the SDK key only when the dedicated benchmark variable is absent',()=>{
 assert.equal(benchmarkKey({}),undefined)
 assert.equal(benchmarkKey({PULLPRICE_KEY:'client'}),'client')
 assert.equal(benchmarkKey({PULLPRICE_KEY:'client',PULLPRICE_API_KEY:'chosen'}),'chosen')
 assert.equal(benchmarkKey({PULLPRICE_KEY:'client',PULLPRICE_API_KEY:''}),'')
})
