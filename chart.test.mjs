import {test} from 'node:test'
import assert from 'node:assert/strict'
import {product, render} from './chart.mjs'

test('resolve clean IDs locally',()=>{
  for (const input of ['551458','https://www.tcgplayer.com/product/551458/nuu']) assert.equal(product(input),551458)
  for (const input of ['0','001','4/4','https://example.com/product/42','https://www.tcgplayer.com/product/42?key=secret']) assert.throws(()=>product(input))
})
test('never interpolate across missing or carried days',()=>{
  const points=[1,2,3,4,6,7].map(i=>({date:'2026-12-0'+i,usd:i===7?null:1,observed:i!==3}))
  const html=render([{name:'<script>',points,tcgplayerProductId:42}],'test')
  assert.equal(html.match(/<line /g).length,1)
  assert.equal(html.match(/<circle /g).length,4)
  assert.doesNotMatch(html,/<script>|NaN|Infinity/)
  assert.match(html,/signup\?via=gh-chart/)
})
test('single day and unknown products remain distinct',()=>{
  const html=render([{points:[],tcgplayerProductId:1},{points:[{observed:true,usd:5,date:'2026-01-01'}],tcgplayerProductId:2}],'test')
  assert.match(html,/No observed/)
  assert.match(html,/cx="300" cy="90"/)
})
