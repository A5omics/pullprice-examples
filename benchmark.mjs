// Node 22+. A complete run uses 192 calls at up to 96/minute. Requires Hobby or higher.
// Only public card names and product identifiers are fixtures. No response bodies are logged.
import {setTimeout as wait} from 'node:timers/promises'
import {writeFileSync} from 'node:fs'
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
export async function run(key,checks){
 for(const [i,r] of selections.entries()){
  const id=ids[i],pair=[id,ids[(i+1)%ids.length]]
  const paths={search:'search?q='+encodeURIComponent(r.name)+'&limit=5',quote:'quotes?tcgplayer_ids='+id,batch:'cards?tcgplayer_ids='+pair.join(','),history:'history?tcgplayer_ids='+id+'&days=30'}
  const kinds=Object.keys(paths)
  for(const kind of [...kinds.slice(i%4),...kinds.slice(0,i%4)])for(let attempt=1;attempt<=2;attempt++){
    const start=performance.now(),row={i,kind,attempt,valid:false,status:0}
    try{
      const res=await fetch('https://api.pull-price.com/v1/'+paths[kind],{headers:{authorization:'Bearer '+key,'user-agent':'PullPrice/1.0 (synthetic check)'},redirect:'error',signal:AbortSignal.timeout(10000)})
      row.status=res.status
      const body=await res.arrayBuffer()
      row.ms=+(performance.now()-start).toFixed(2)
      row.bytes=body.byteLength
      row.colo=res.headers.get('cf-ray')?.split('-').pop()
      row.cache=res.headers.get('x-cache')
      for(const [,phase,dur] of (res.headers.get('server-timing')||'').matchAll(/(auth|limit|data|worker);dur=(\d+)/g))row[phase]=+dur
      const {data}=JSON.parse(new TextDecoder().decode(body))
      row.valid=res.ok&&!!data?.length&&(kind==='search'?data.some(x=>typeof x.name==='string'&&x.name.toLowerCase().includes(r.name.toLowerCase())):
        kind==='batch'?data.length===2&&pair.every((v,j)=>v===data[j].tcgplayerProductId):
        data[0].tcgplayerProductId===id&&(kind==='quote'?data[0].price>0&&data[0].status==='quoted':data[0].history.some(p=>p.observed&&p.avg>0)))
    }catch{row.ms??=+(performance.now()-start).toFixed(2)}
    checks.push(row)
    if(row.status===401)throw Error('No active test authorization')
    if(!row.status||row.status===429||row.status>=500||checks.filter(x=>!x.valid).length>6)throw Error('Pause on service failure or repeated validation errors')
    await wait(Math.max(325,630-row.ms))
  }
 }
}

if (process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href){
 const key=process.env.PULLPRICE_API_KEY
 if(!key)throw Error('Set PULLPRICE_API_KEY before running. This uses 192 calls.')
 const report={at:new Date(),checks:[]}
 try{
   await run(key,report.checks)
   report.passed=report.checks.length===192&&report.checks.every(x=>x.valid)
   if(!report.passed)process.exitCode=1
 }finally{
   writeFileSync('timings.json',JSON.stringify(report,null,2))
   console.log('Recorded',report.checks.length,'requests. Results in timings.json')
 }
}
