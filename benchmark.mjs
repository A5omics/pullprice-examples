// Node 22+. Start offline. --quick uses 8 calls. --full and --hobby each use 192.
// Only public card names and product identifiers are fixtures. No response bodies are logged.
import {setTimeout as wait} from 'node:timers/promises'
import {readFileSync,writeFileSync} from 'node:fs'
import {pathToFileURL} from 'node:url'
const selections=[
  {
    "name": "Gladiolus Amicitia",
    "tcgplayerProductId": 628429
  },
  {
    "name": "Nidoran F",
    "tcgplayerProductId": 515994
  },
  {
    "name": "Eloquent Eulogy",
    "tcgplayerProductId": 548346
  },
  {
    "name": "Zell Dincht",
    "tcgplayerProductId": 629759
  },
  {
    "name": "Nidorina",
    "tcgplayerProductId": 516000
  },
  {
    "name": "Nuu, Alluring Desire",
    "tcgplayerProductId": 551458
  },
  {
    "name": "Zenos yae Galvus",
    "tcgplayerProductId": 630714
  },
  {
    "name": "Nidoqueen",
    "tcgplayerProductId": 516004
  },
  {
    "name": "Arousing Wave",
    "tcgplayerProductId": 551460
  },
  {
    "name": "Adventurer's Inn",
    "tcgplayerProductId": 630853
  },
  {
    "name": "Nidoran M",
    "tcgplayerProductId": 516006
  },
  {
    "name": "Undertow Stilettos",
    "tcgplayerProductId": 551461
  },
  {
    "name": "Commune with Beavers",
    "tcgplayerProductId": 630855
  },
  {
    "name": "Nidorino",
    "tcgplayerProductId": 516016
  },
  {
    "name": "Enigma, Ledger of Ancestry",
    "tcgplayerProductId": 551472
  },
  {
    "name": "Bartz and Boko",
    "tcgplayerProductId": 630856
  },
  {
    "name": "Clefairy",
    "tcgplayerProductId": 516030
  },
  {
    "name": "Heirloom of Rabbit Hide",
    "tcgplayerProductId": 551474
  },
  {
    "name": "Gilgamesh, Master-at-Arms",
    "tcgplayerProductId": 630858
  },
  {
    "name": "Clefable",
    "tcgplayerProductId": 516036
  },
  {
    "name": "Truths Retold",
    "tcgplayerProductId": 551475
  },
  {
    "name": "Firion, Wild Rose Warrior",
    "tcgplayerProductId": 630859
  },
  {
    "name": "Jigglypuff",
    "tcgplayerProductId": 516108
  },
  {
    "name": "Uphold Tradition",
    "tcgplayerProductId": 551476
  }
]
const ids=selections.map(x=>x.tcgplayerProductId)
export async function run(key,checks,mode,{request=fetch,pause=wait}={}){
 if(!['--quick','--full','--hobby'].includes(mode)||!key) throw Error('Choose a mode and supply an API key.')
 const interval=mode==='--hobby'?630:2200
 for(const [i,r] of selections.entries()){
  if(mode==='--quick'&&i>0)break
  const id=ids[i],pair=[id,ids[(i+1)%ids.length]]
  const paths={
    search:'search?q='+encodeURIComponent(r.name)+'&limit=5',
    quote:'quotes?tcgplayer_ids='+id,
    batch:'cards?tcgplayer_ids='+pair.join(','),
    history:'history?tcgplayer_ids='+id+'&days=30'
  }
  const kinds=Object.keys(paths)
  for(const kind of [...kinds.slice(i%4),...kinds.slice(0,i%4)])for(let attempt=1;attempt<=2;attempt++){
    const start=performance.now(),row={i,kind,attempt,valid:false,status:0}
    try{
      const res=await request('https://api.pull-price.com/v1/'+paths[kind],{
        headers:{authorization:'Bearer '+key,'user-agent':'PullPrice/1.0 (synthetic check)'},
        redirect:'error',signal:AbortSignal.timeout(10000)
      })
      row.status=res.status
      const body=await res.arrayBuffer()
      row.ms=+(performance.now()-start).toFixed(2)
      row.bytes=body.byteLength
      row.colo=res.headers.get('cf-ray')?.split('-').pop()
      row.cache=res.headers.get('x-cache')
      for(const [,phase,dur] of (res.headers.get('server-timing')||'').matchAll(/(auth|limit|data|worker);dur=(\d+)/g))row[phase]=+dur
      const {data}=JSON.parse(new TextDecoder().decode(body))
      if(res.status===200 && Array.isArray(data) && data.length){
        if(kind==='search'){
          row.valid=data.some(x=>typeof x.name==='string'&&x.name.toLowerCase().includes(r.name.toLowerCase()))
        }else if(kind==='batch'){
          row.valid=data.length===2&&pair.every((v,j)=>v===data[j].tcgplayerProductId)
        }else if(data[0].tcgplayerProductId===id){
          row.valid=kind==='quote'
            ? data[0].price>0&&data[0].status==='quoted'
            : data[0].history.some(p=>p.observed&&p.avg>0)
        }
      }
    }catch{
      if(row.bytes===undefined)row.status=0
      row.ms??=+(performance.now()-start).toFixed(2)
    }
    checks.push(row)
    if(row.status===401)throw Error('Check your API key.')
    if(row.status===429)throw Error('Rate limit or monthly quota reached. Check remaining allowance before retrying.')
    if(!row.status||row.status>=500||checks.filter(x=>!x.valid).length>6)throw Error('Pause on service failure or repeated validation errors')
    await pause(Math.max(325,interval-row.ms))
  }
 }
}

// Nearest rank. Keep errors in the denominator but out of the useful timings.
export function summarize(checks){
 const groups=new Map()
 for(const row of checks){
   const label=[row.colo||'unknown',row.kind,row.cache||'unknown'].join('/')
   if(!groups.has(label))groups.set(label,[])
   groups.get(label).push(row)
 }
 return [...groups].sort(([a],[b])=>a.localeCompare(b)).map(([group,rows])=>{
   const useful=rows.filter(r=>r.status===200&&r.valid)
   function rank(field,p){
     const values=useful.map(r=>r[field]).filter(Number.isFinite).sort((a,b)=>a-b)
     if(!values.length||values.length!==useful.length)return null
     return values[Math.ceil(p*values.length)-1]
   }
   const errors=rows.filter(r=>r.status!==200).length
   return {group,n:rows.length,errors,errorPct:+(100*errors/rows.length).toFixed(2),
     unusable:rows.length-useful.length,ms50:rank('ms',.5),ms95:rank('ms',.95),
     bytes50:rank('bytes',.5),bytes95:rank('bytes',.95)}
 })
}

export function benchmarkKey(env){
 return env.PULLPRICE_API_KEY ?? env.PULLPRICE_KEY
}

if (process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href){
 const [mode,file,...extra]=process.argv.slice(2)
 if(!mode){
   console.log('Offline: node benchmark.mjs --report timings.json')
   console.log('With PULLPRICE_KEY or PULLPRICE_API_KEY: --quick (8 calls), --full (192 calls), --hobby (192 calls at Hobby pace)')
 }else if(mode==='--report'&&file&&!extra.length){
   console.table(summarize(JSON.parse(readFileSync(file,'utf8')).checks))
 }else{
   if(!['--quick','--full','--hobby'].includes(mode)||file)throw Error('Run without arguments for usage.')
   const key=benchmarkKey(process.env)
   if(!key)throw Error('Set PULLPRICE_KEY or PULLPRICE_API_KEY in the environment.')
   const report={at:new Date().toISOString(),checks:[]}
   const output='timings-'+Date.now()+'.json'
   try{
     await run(key,report.checks,mode)
     report.passed=report.checks.length===(mode==='--quick'?8:192)&&report.checks.every(x=>x.valid)
     if(!report.passed)process.exitCode=1
   }finally{
     writeFileSync(output,JSON.stringify(report,null,2),{flag:'wx',mode:0o600})
     console.table(summarize(report.checks))
     console.log('Recorded',report.checks.length,'calls in',output)
   }
 }
}
