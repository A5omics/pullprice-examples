import test from 'node:test'
import assert from 'node:assert/strict'
import {fileURLToPath} from 'node:url'
import {readFileSync} from 'node:fs'
import {previewCatalog} from './join.mjs'
import {run,exportDays} from './tcgcsv-history.mjs'

const path = fileURLToPath(new URL('catalog-pokemon.json',import.meta.url))
const rows = JSON.parse(readFileSync(path)).results
const token = previewCatalog('tcgcsv','pokemon',rows,[0,1]).selection
test('offline sample has 46 observed days, 14 blanks and no network',async t=>{
  const fetch = t.mock.method(globalThis,'fetch',()=>assert.fail())
  const [, ...data] = (await run(['--sample'],'fake')).trim().split('\n')
  assert.equal(data.length,60)
  assert.equal(data.filter(r=>r.endsWith(',0,')).length,14)
  assert.equal(data.filter(r=>r.startsWith('0,565454,Holofoil,')&&!r.endsWith(',')).length,20)
  assert.equal(data.at(-1),'1,516654,Holofoil,2026-12-30,1,0.28')
  assert.equal(fetch.mock.callCount(),0)
})
test('selection rejects drift, extra flags and missing credentials offline',async t=>{
  const fetch = t.mock.method(globalThis,'fetch',()=>assert.fail())
  const args = ['--selected','pokemon',path,token]
  await assert.rejects(run(args,''),/PULLPRICE_KEY/)
  await assert.rejects(run([...args,'extra'],'fake'),/--sample/)
  await assert.rejects(run([...args.slice(0,3),token.replace('0,1','1,0')],'fake'),/changed/)
  assert.equal(fetch.mock.callCount(),0)
})
test('one batch restores file order, excludes carried averages and rejects a mismatched finish',async t=>{
  let mismatch = false
  const fetch = t.mock.method(globalThis,'fetch',async (url,init)=>{
    assert.equal(url,'https://api.pull-price.com/v1/history?tcgplayer_ids=565454,516654&days=30')
    assert.equal(init.headers.Authorization,'Bearer fake')
    const data = rows.map(({productId},i)=>({
      tcgplayerProductId:productId,game:'pokemon',printing:mismatch && i ? 'Normal' : 'Holofoil',
      market:{price:12,currency:'USD'},history:[
        {date:'2026-01-02',observed:false,avg:7},
        {date:'2026-01-01',observed:true,avg:i+1}
      ]
    })).reverse()
    return Response.json({currency:'USD',lane:'raw',days:30,data,missing:[]})
  })
  const args = ['--selected','pokemon',path,token]
  assert.deepEqual((await run(args,'fake')).trim().split('\n').slice(1),[
    '0,565454,Holofoil,2026-01-01,1,1','0,565454,Holofoil,2026-01-02,0,',
    '1,516654,Holofoil,2026-01-01,1,2','1,516654,Holofoil,2026-01-02,0,'])
  assert.equal(fetch.mock.callCount(),1)
  mismatch = true
  await assert.rejects(run(args,'fake'),/row 1/)
})
test('reject unsafe cells, invalid dates, repeated dates and nonpositive prices',()=>{
  const point = {date:'2026-01-01',observed:true,usd:1}
  const row = {index:0,tcgplayerProductId:1,printing:'Normal',points:[point]}
  for(const printing of ['=1+1',' +2','X,Y','A\nB'])assert.throws(()=>exportDays([{...row,printing}]))
  for(const points of [[point,point],[{...point,usd:0}],[{...point,date:'2026-02-30'}]])
    assert.throws(()=>exportDays([{...row,points}]))
  assert.ok(exportDays([{...row,points:[{...point,usd:null}]}]).endsWith(',1,\n'))
})
test('published commands and dated CSV rows agree with the local files', async ()=>{
  const guide = readFileSync(new URL('tcgcsv-history.md',import.meta.url),'utf8')
  assert.ok(guide.includes('node tcgcsv-history.mjs --selected pokemon catalog-pokemon.json '+token+'\n'))
  assert.ok(guide.includes(previewCatalog('tcgcsv','pokemon',rows,[0,1]).signup))
  const csv = (await run(['--sample'])).trim().split('\n')
  assert.deepEqual(guide.split('```csv\n')[1].split('\n```')[0].split('\n'),[csv[0],csv[30],csv[60]])
})
