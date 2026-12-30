import test from 'node:test'
import assert from 'node:assert/strict'
import {report} from './public-report.mjs'
import {discover} from './discover.mjs'
const ids=['517045','630870']
function sample(){
  const products=ids.map((value,i)=>{
    const row=discover({by:'product',value}).candidates[0]
    return {...row,source:'https://api.pull-price.com/prices/'+row.edition+'.csv',
      checkedUTC:'2026-12-30',asOf:'2026-12-'+(30-i),basis:'market',status:'quoted',
      printing:i?'Normal':'Holofoil',marketUsdCents:i?9:1230}
  })
  return {matches:2,products,missingProductIds:[]}
}
test('per-row dates, amounts, sources and pair survive a pasted product link',()=>{
  const text=report(['https://tcgplayer.com/product/517045?note=private',ids[1]],sample())
  assert.match(text,/pokemon-151\.csv.*Holofoil \| 12\.30 \| 2026-12-30/)
  assert.match(text,/mtg-final-fantasy\.csv.*Normal \| 0\.09 \| 2026-12-29/)
  assert.match(text,/product=517045&compare=630870/)
  assert.doesNotMatch(text,/private|total/i)
})
test('do not show stale or nonmarket amounts, unsafe markup or zero substitutes',()=>{
  for(const status of ['missing','not_market','too_old','unknown_finish']){
    const data=sample()
    Object.assign(data.products[1],{status,printing:'Foil|[x](url)',marketUsdCents:null})
    const line=report(ids,data).split('\n').find(s=>s.startsWith('| 630870'))
    assert.match(line,/Foil&#124;.* \|  \|  \| /)
    assert.doesNotMatch(line,/\[x\]|0\.00|0\.09/)
  }
})
test('reject identity drift, changed sources, duplicate or missing rows and invalid quoted fields',()=>{
  for(const change of [{name:'other'},{edition:'other'},{collectorNumber:'different'},{card:'other'},
    {source:'other'},{preview:'other'},{tcgplayerProductId:517045},{asOf:'2026-12-22'},
    {asOf:'2026-12-31'},{asOf:'2026-02-30'},{asOf:null},{checkedUTC:'2026-12-29'},
    {marketUsdCents:1.1},{marketUsdCents:0},{basis:'low_ask'},{printing:null},{printing:'X\nY'}]){
    const data=sample()
    Object.assign(data.products[1],change)
    assert.throws(()=>report(ids,data))
  }
  assert.throws(()=>report(ids,{...sample(),products:[]}))
  assert.throws(()=>report(['517045','517045'],sample()))
})
test('unresolved IDs keep their place and never turn a partial batch into a pair',()=>{
  const data={...sample(),missingProductIds:[999999999]}
  const text=report(['517045','999999999','630870'],data)
  assert.match(text,/517045 .*\n\| 999999999 \| No public match .*\n\| 630870 /)
  assert.match(text,/python3 pullprice.py 517045 999999999 630870/)
  assert.doesNotMatch(text,/compare=/)
  assert.match(report(['999999999'],{matches:0,products:[],missingProductIds:[999999999]}),/product=999999999/)
})

test('a successful multi-game report carries the full selection into observed history',()=>{
  const data=sample()
  const row=discover({by:'product',value:'551458'}).candidates[0]
  data.products.push({...data.products[0],...row,source:'https://api.pull-price.com/prices/'+row.edition+'.csv'})
  data.matches++
  const text=report([...ids,'https://tcgplayer.com/product/551458?private=hidden'],data)
  assert.ok(text.includes("node history-report.mjs 517045 630870 551458"))
  assert.ok(text.includes('python3 pullprice.py --history 30 --observed-only 517045 630870 551458'))
  assert.ok(text.includes('estimate?products=3&refreshes=1&days=30'))
  assert.ok(text.includes('/signup?via=github'))
  assert.doesNotMatch(text,/hidden|compare=/)
})
