import {test} from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import vm from 'node:vm'

const script=readFileSync(new URL('./PriceAlerts.gs',import.meta.url),'utf8')
const header='Product ID,Card,Game,Printing,USD,Basis,As of,Rule,Target USD,Status'
const hit='1,Card A,Game,Foil,10,market,2026-12-26,below,15,hit'
const stale='2,Card B,Game,Normal,25,low_ask,2026-12-24,above,20,stale'
function sample(rows,status=200){
  const calls=[]
  const ui={ButtonSet:{OK:'ok'},alert:(...args)=>calls.push(args)}
  const context={
    SpreadsheetApp:{getUi:()=>ui},
    UrlFetchApp:{fetch:(url,opt)=>{
      assert.equal(url,'https://api.pull-price.com/sheets/demo.csv')
      assert.equal(opt.followRedirects,false)
      return {getResponseCode:()=>status,getContentText:()=>rows.join('\n')}
    }},
    Utilities:{parseCsv:s=>s.split('\n').map(line=>line.split(','))}
  }
  vm.runInNewContext(script,context)
  return {calls,preview:context.previewPullPriceAlerts,parse:context.pullPriceMatches_}
}
test('preview works with no private sheet, mail, properties or trigger services',()=>{
  const {calls,preview}=sample([header,hit,stale])
  preview()
  assert.equal(calls.length,1)
  assert.match(calls[0][0],/1 of 2 matched/)
  assert.match(calls[0][1],/USD 10 .*2026-12-26.*below \$15 → hit/)
  assert.match(calls[0][1],/low_ask.*stale/)
  assert.match(calls[0][1],/No email sent/)
})
test('no matches still explains each target',()=>{
  const {calls,preview}=sample([header,stale])
  preview()
  assert.match(calls[0][0],/0 of 1 matched/)
})
test('unexpected rows and HTTP errors cannot become a preview',()=>{
  for(const [rows,status] of [[[header],200],[[header,hit,hit],200],[[header,hit.replace('hit','unexpected')],200],[[header,hit],302],[[header,hit],503]]){
    const {calls,preview}=sample(rows,status)
    assert.throws(preview)
    assert.equal(calls.length,0)
  }
})
test('the daily path suppresses repeats and holds previous matches through stale prices',()=>{
  const {parse}=sample([])
  const rows=[header,hit,stale].join('\n')
  const result=parse(rows,{'2':'above:20'})
  assert.equal(result.lines.length,1)
  assert.equal(result.active[2],'above:20')
  assert.equal(parse(rows,result.active).lines.length,0)
})
