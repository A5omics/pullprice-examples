// Node 20+. No server, browser scripts or external chart dependencies.
import {readFileSync, writeFileSync, mkdtempSync} from 'node:fs'
import {join} from 'node:path'
import {pathToFileURL} from 'node:url'
import {createInterface} from 'node:readline/promises'
import {createTracker} from './tracker.mjs'

export function product(input) {
  const match = /^(?:https:\/\/www\.tcgplayer\.com\/product\/)?([1-9]\d{0,8})(?:\/[a-zA-Z0-9_-]*)?$/.exec(input)
  if (!match || (input.includes('/') && !input.startsWith('https://'))) throw Error('Use an ID or clean https://www.tcgplayer.com/product/123 link.')
  return Number(match[1])
}

const escape = value => String(value).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
const usd = value => '$'+value.toFixed(2)
const day = 86400000
function panel(row) {
  const title = escape(row.name || 'Unknown product')+' · #'+row.tcgplayerProductId
  const head = '<section><h2>'+title+'</h2><p>'+escape(row.printing || 'Printing unavailable')+' · '+escape(row.status)+'</p>'
  const points = row.points.filter(p=>p.observed && Number.isFinite(p.usd) && p.usd>0)
  if (!points.length) return head+'<p>No observed daily averages.</p></section>'
  const lo = Math.min(...points.map(p=>p.usd)), hi = Math.max(...points.map(p=>p.usd))
  const start = Date.parse(row.points[0].date), end = Date.parse(row.points.at(-1).date)
  const x = p => end===start ? 300 : 10+580*(Date.parse(p.date)-start)/(end-start)
  const y = p => hi===lo ? 90 : 170-160*(p.usd-lo)/(hi-lo)
  const chart = points.map((p,i)=>{
    const prev = points[i-1]
    const line = prev && Date.parse(p.date)-Date.parse(prev.date)===day
      ? '<line x1="'+x(prev)+'" y1="'+y(prev)+'" x2="'+x(p)+'" y2="'+y(p)+'"/>' : ''
    return line+'<circle cx="'+x(p)+'" cy="'+y(p)+'" r="3"><title>'+escape(p.date)+' '+usd(p.usd)+'</title></circle>'
  }).join('')
  return head+'<b>'+usd(lo)+' – '+usd(hi)+'</b> · '+points.length+' observed days'+
    '<svg viewBox="0 0 600 180" role="img" aria-label="Daily USD averages. Values in table below.">'+chart+'</svg>'+
    '<footer>'+escape(row.points[0].date)+'<span>'+escape(row.points.at(-1).date)+'</span></footer>'+
    '<details><summary>Daily averages</summary><table><tr><th>UTC</th><th>USD</th></tr>'+
    points.map(p=>'<tr><td>'+escape(p.date)+'</td><td>'+usd(p.usd)+'</td></tr>').join('')+'</table></details></section>'
}

export function render(rows, label) {
  return '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'+
    '<meta name="referrer" content="no-referrer"><title>PullPrice · Printing history</title>'+
    '<style>body{margin:5vw auto;width:92%;max-width:720px;background:#10182a;color:#f4f5fc;font:17px/1.5 system-ui}section{padding:4%;background:#1a2840;margin:24px 0;border-radius:16px}h2{margin:0;font-size:1.2em}svg{display:block;width:100%;margin-top:18px;background:#10182a;stroke:#65e3cd;stroke-width:2;fill:#65e3cd}footer{display:flex;justify-content:space-between;color:#bbcae5}a,summary{color:#65e3cd;cursor:pointer}td{padding-right:22px}</style>'+
    '<h1>Printing history</h1><p>'+escape(label)+' · Raw daily averages in USD. Each chart has its own scale. Gaps exclude carried and missing prices.</p>'+
    rows.map(panel).join('')+'<a href="https://api.pull-price.com/signup?via=gh-chart">Get a free key for your own cards →</a></html>'
}

function sample() {
  const batch = JSON.parse(readFileSync(new URL('./nuu-history-2026-12-30.json',import.meta.url)))
  return batch.data.map(row=>({...row,status:'sample',points:row.history.reverse().map(p=>({...p,usd:p.avg}))}))
}

async function main(args) {
  const offline = args.length===1 && args[0]==='--sample'
  const ids = offline ? [] : [...new Set(args.map(product))]
  if (!offline && (ids.length<1 || ids.length>2)) throw Error('Use --sample or one to two product IDs.')
  const load = offline ? sample : createTracker()
  const save = async () => {
    const rows = await load(ids,30)
    const html = render(rows,offline ? 'Offline sample · 2026-12-30' : 'Fetched '+new Date().toISOString())
    const file = join(mkdtempSync('chart-'),'index.html')
    writeFileSync(file,html,{flag:'wx',mode:0o600})
    console.log(file)
  }
  await save()
  if (!offline && process.stdin.isTTY) {
    const prompt = createInterface({input:process.stdin,output:process.stdout})
    try {
      while ((await prompt.question('Refresh for one more request before retries? [y/N] ')).trim().toLowerCase()==='y') await save()
    } finally { prompt.close() }
  }
}

if (process.argv[1] && pathToFileURL(process.argv[1]).href===import.meta.url)
  main(process.argv.slice(2)).catch(err=>{console.error(err.message); process.exitCode=1})
