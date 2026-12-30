// Format one lookupPublicCards auto response without another network request.
import {discover,productId} from './discover.mjs'

const check = value => {
  if (!value) throw Error('Cannot verify the public comparison. Check IDs, editions, dates and market sources.')
}
function day(value) {
  check(typeof value==='string' && /^\d{4}-\d{2}-\d{2}$/.test(value) &&
    Number.isFinite(Date.parse(value)) && new Date(value).toISOString().slice(0,10)===value)
  return Date.parse(value)/86400000
}
function label(value) {
  check(typeof value==='string' && value.trim() && !/\p{C}/u.test(value))
  return value.replace(/[\\|`*_~[\]<>!&]/g,c=>'&#'+c.codePointAt(0)+';')
}

export function report(values,data) {
  const ids=values.map(productId)
  check(ids.length && ids.length<=10 && !ids.includes(null) && new Set(ids).size===ids.length)
  const {products,missingProductIds:missing}=data
  check(Array.isArray(products) && Array.isArray(missing) && products.length===data.matches &&
    products.length+missing.length===ids.length && new Set(missing).size===missing.length)
  const rows=[]
  let checked, index=0
  for (const id of ids) {
    if (missing.includes(Number(id))) {
      rows.push('| '+id+' | No public match | | | | | |')
      continue
    }
    const p=products[index++]
    const found=discover({by:'product',value:id})
    const expected=found.candidates[0]
    check(found.matches===1 && p && ['tcgplayerProductId','edition','card','collectorNumber','name','preview']
      .every(k=>p[k]===expected[k]) && p.source==='https://api.pull-price.com/prices/'+p.edition+'.csv')
    checked ??= p.checkedUTC
    check(checked===p.checkedUTC)
    const today=day(checked)
    const age=p.asOf===null?null:today-day(p.asOf)
    check(age===null || age>=0)
    const cents=p.marketUsdCents
    const quoted=p.status==='quoted'
    if (quoted) check(p.basis==='market' && age!==null && age<=7 && p.printing?.trim() &&
      Number.isSafeInteger(cents) && cents>0)
    else check(cents===null && ['missing','too_old','unknown_finish','not_market'].includes(p.status))
    const amount=quoted?Math.floor(cents/100)+'.'+String(cents%100).padStart(2,'0'):''
    const name='['+label(p.name)+']('+p.card+')'
    const set='['+p.edition+']('+p.source+')'
    rows.push('| '+[id,name,set,p.printing?label(p.printing):'',amount,quoted?p.asOf:'',
      '['+p.status.replaceAll('_',' ')+']('+p.preview+')'].join(' | ')+' |')
  }
  check(index===products.length)
  const lines=['## PullPrice public market prices','',
    '| Product ID | Card | Set CSV | Finish | USD | As of UTC | History preview |',
    '|---|---|---|---|---:|---|---|',...rows,'']
  if (checked) lines.push('Checked '+checked+' UTC. Blank amounts are unavailable.','')
  if (ids.length<=2) {
    const url='https://api.pull-price.com/try?via=github&product='+ids.join('&compare=')
    lines.push('['+(missing.length?'Check the requested IDs in the full catalog':'Preview price history')+']('+url+')')
  } else {
    lines.push('### Get 30 days of history for all '+ids.length+' IDs','',
      '[Estimate API calls](https://api.pull-price.com/v1/estimate?products='+ids.length+'&refreshes=1&days=30) · [Get a free key](https://api.pull-price.com/signup?via=github)','',
      'Set PULLPRICE_KEY locally and keep it out of chat. Run one command only. Each uses API quota.','',
      'From the mcp directory with Node.js (no Python needed for history)','',
      '```sh','node history-report.mjs '+ids.join(' '),'```','',
      'Alternatively, from the repository root with Python 3.10+','',
      '```sh','python3 pullprice.py --history 30 --observed-only '+ids.join(' '),'```','',
      'Check each printing. Daily observations may include asks. Leave gaps blank.')
    if (missing.length) lines.push('','Check current coverage for all IDs with `python3 pullprice.py '+ids.join(' ')+'`.')
  }
  return lines.join('\n').trimEnd()
}
