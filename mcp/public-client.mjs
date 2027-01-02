import {readerEnv} from './public-env.mjs'
import {Client} from '@modelcontextprotocol/sdk/client/index.js'
import {StdioClientTransport} from '@modelcontextprotocol/sdk/client/stdio.js'
import {fileURLToPath} from 'node:url'

const args=process.argv.slice(2)
const markdown=args[0]==='report'
const [edition,by,value,page='1',extra] = markdown ? ['auto','batch',...args.slice(1)] : args
const includeMarket=edition==='prices'
const sets=edition==='sets'
const fab=edition==='fab'
const japanese=edition==='japanese'
const retail=edition==='retail'
const includeRegional=edition==='regional'
const links=edition==='links'||includeMarket||includeRegional||retail
const batch=by==='batch'
const values=args.slice(markdown?1:2)
if (sets ? !value || extra !== undefined || !/^[1-9][0-9]*$/.test(page) : fab ? args.length!==2 : japanese ? !['cardmarket','tcgplayer'].includes(by) || !values.length || values.length>10 ||
    values.some(v=>!(/^[1-9][0-9]{0,8}$/).test(v)) : links ? !by || args.length>(retail?3:11) : !value || (batch ? values.length>10 : extra !== undefined || !/^[1-9][0-9]*$/.test(page))) {
  console.error('Usage: node public-client.mjs EDITION number|name|product VALUE [PAGE]')
  console.error('   or: node public-client.mjs EDITION batch PRODUCT_ID [PRODUCT_ID ...]')
  console.error('   or: node public-client.mjs links|prices|regional CARD_URL [CARD_URL ...] (up to ten)')
  console.error('   or: node public-client.mjs retail CARD_URL [CARD_URL]')
  console.error('   or: node public-client.mjs report ID_OR_URL_OR_TITLE [ID_OR_URL_OR_TITLE ...]')
  console.error('   or: node public-client.mjs japanese cardmarket|tcgplayer ID [ID ...]')
  console.error('   or: node public-client.mjs sets GAME QUERY [PAGE]')
  console.error('   or: node public-client.mjs fab COLLECTOR_NUMBER_OR_PRODUCT_ID')
  process.exit(1)
}
const client = new Client({name:'pullprice-public-example',version:'1.0.0'})
try {
  await client.connect(new StdioClientTransport({
    command:process.execPath,env:readerEnv(process.env.PATH),
    args:[fileURLToPath(new URL('public-server.mjs',import.meta.url))]
  }))
  const result = await client.callTool(sets ? {name:'searchSetCoverage',arguments:{game:by,query:value,page:Number(page)}} : fab ? {name:'matchFabMarvelPair',arguments:{value:by}} : japanese ?
    {name:'matchJapanesePokemonIds',arguments:{market:by,ids:values.map(Number)}} :
    retail ? {name:'lookupMagicRetail',arguments:{urls:process.argv.slice(3)}} :
    links ? {name:'resolvePublicCardLinks',arguments:{urls:process.argv.slice(3),includeMarket,includeRegional}} :
    batch ? {name:'lookupPublicCards',arguments:{edition,values}} :
    {name:'lookupPublicCard',arguments:{edition,by,value,page:Number(page)}})
  if (result.isError || !result.structuredContent) {
    console.error(result.content[0]?.text || 'Lookup failed')
    process.exitCode = 1
  } else if (markdown) {
    const {report}=await import('./public-report.mjs')
    console.log(report(values,result.structuredContent))
  } else console.log(JSON.stringify(result.structuredContent,null,2))
} catch (error) {
  console.error(error.message)
  process.exitCode=1
} finally {
  await client.close()
}
