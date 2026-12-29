import {Client} from '@modelcontextprotocol/sdk/client/index.js'
import {StdioClientTransport} from '@modelcontextprotocol/sdk/client/stdio.js'
import {fileURLToPath} from 'node:url'
import {byTitle} from './title.mjs'
import {run} from './workflow.mjs'

const args = process.argv.slice(2)
const usage = `node client.mjs estimate PRODUCTS REFRESHES_PER_MONTH DAYS
node client.mjs watch PRODUCT_ID:CARD_UUID [...] [--max-age-days 0-7 | --days 1-90 [--view summary|observations]]
node client.mjs title "Exact catalog title" --game CODE [--set CODE] [--number TEXT] [--page 1-20] [--id CARD_UUID [--days 1-90 [--view summary|observations]]]
node client.mjs search "Card name" --game CODE [--set CODE] [--number TEXT] [--page 1-20]
  [--id CARD_UUID [--days 1-90 [--view summary|observations]]]
node client.mjs [charizard|cloud|nuu] [card-uuid] [1-90] [summary|observations]`
if (args[0] === '--help') {
  console.log(usage)
  process.exit(0)
}
const needsKey = args.length > 0 && args[0] !== 'estimate'
const key = needsKey ? process.env.PULLPRICE_KEY?.trim() : ''
if (needsKey && !key) {
  console.error('Set PULLPRICE_KEY in the environment for search, quotes or history. Get a free key at https://api.pull-price.com/signup?via=github')
  process.exit(1)
}
const client = new Client({name:'pullprice-example', version:'1.0.0'})
const transport = new StdioClientTransport({
  command:process.execPath,
  args:[fileURLToPath(new URL('pullprice-mcp.mjs', import.meta.url))],
  env:{PULLPRICE_KEY:key}
})
try {
  await client.connect(transport)
  const invoke = async (name, params) => {
    const result = await client.callTool({name, arguments:params})
    if (result.isError || !result.structuredContent) {
      console.error(name + ' failed. Check API status, key and request limits.')
      throw new Error('Tool failed')
    }
    return result.structuredContent
  }
  const output = args[0] === 'title' ? await byTitle(invoke,args.slice(1),client.getServerVersion()?.version==='1.2.0') : await run(invoke,args)
  console.log(JSON.stringify(output, null, 2))
} catch (error) {
  if (error.message === 'Choose a listed card with a product ID') console.error(error.message)
  else if (error.message !== 'Tool failed') console.error('Check setup.mjs and command arguments.\n' + usage)
  process.exitCode = 1
} finally {
  await client.close()
}
