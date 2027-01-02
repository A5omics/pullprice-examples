import {readerEnv} from './public-env.mjs'
// Generate a local stdio configuration. Never copy process.env into the JSON.
import {execFileSync} from 'node:child_process'
import {fileURLToPath} from 'node:url'
import {dirname,isAbsolute} from 'node:path'
import {Client} from '@modelcontextprotocol/sdk/client/index.js'
import {StdioClientTransport} from '@modelcontextprotocol/sdk/client/stdio.js'

async function config(live) {
  let python
  try {
    python = execFileSync('python3',['-I','-c','import shutil,ssl,csv,json; print(shutil.which("python3"))'],
      {encoding:'utf8',timeout:5000,env:{PATH:process.env.PATH}}).trim()
    if (!isAbsolute(python)) throw Error()
  } catch { throw Error('Check python3 on PATH. Use Python 3.10+ with SSL support.') }
  const entry = {command:process.execPath,args:[fileURLToPath(new URL('public-server.mjs',import.meta.url))],
    env:{PATH:dirname(python)}}
  const client = new Client({name:'pullprice-config',version:'1.0.0'})
  try {
    await client.connect(new StdioClientTransport({...entry,env:readerEnv(entry.env.PATH)}),{timeout:10000})
    const {tools} = await client.listTools({}, {timeout:10000})
    const expected = ['lookupPublicCard','lookupPublicCards','discoverPublicCard','resolvePublicCardLinks','lookupMagicRetail','matchJapanesePokemonIds','matchFabMarvelPair','searchSetCoverage']
    if (client.getServerVersion()?.name !== 'pullprice-public' ||
        !expected.every(name=>tools.some(t=>t.name===name))) throw Error('Check the public server version and tool list.')
    const ids = await client.callTool({name:'matchJapanesePokemonIds',arguments:{market:'cardmarket',ids:[557270]}},undefined,{timeout:10000})
    if (ids.isError || ids.structuredContent?.products?.[0]?.tcgplayerProductId!==573596)
      throw Error('Check the local Japanese Pokémon ID directory.')
    const pair=await client.callTool({name:'matchFabMarvelPair',arguments:{value:'MST001'}},undefined,{timeout:10000})
    if(pair.isError || pair.structuredContent?.products?.map(p=>p.tcgplayerProductId).join(',')!=='551458,543928')
      throw Error('Check the local Flesh and Blood pair directory.')
    const coverage=await client.callTool({name:'searchSetCoverage',arguments:{game:'magic',code:'fin-24219'}},undefined,{timeout:10000})
    if(coverage.isError || coverage.structuredContent?.sets?.[0]?.set_code!=='fin-24219')
      throw Error('Check the local set coverage index.')
    if (live) {
      const values = ['517045','630870','551458','516654']
      const result = await client.callTool({name:'lookupPublicCards',arguments:{edition:'auto',values}},
        undefined,{timeout:50000})
      const products = result.structuredContent?.products
      if (result.isError || products?.length !== values.length ||
          !values.every((v,i)=>String(products[i]?.tcgplayerProductId)===v))
        throw Error('Could not verify the four sample products. Check network access and public checklist availability.')
      const {report}=await import('./public-report.mjs')
      const sample=report(values,result.structuredContent)
      const quoted = products.filter(p=>p.status==='quoted' && Number.isSafeInteger(p.marketUsdCents)).length
      console.error('Verified 4 product IDs across 3 games. Market quotes available for '+quoted+' of 4.')
      console.error(sample)
    }
    return {mcpServers:{'pullprice-public':entry}}
  } finally { await client.close() }
}

try {
  const flag=process.argv[2]
  if (process.argv.length>3 || (flag!==undefined && !['--verify','--claude'].includes(flag)))
    throw Error('Usage: node public-config.mjs [--verify | --claude]')
  const settings=await config(flag==='--verify')
  const output=flag==='--claude'
    ? {type:'stdio',...settings.mcpServers['pullprice-public']}
    : settings
  console.log(JSON.stringify(output,null,2))
} catch (error) {
  console.error(error.message)
  process.exitCode=1
}
