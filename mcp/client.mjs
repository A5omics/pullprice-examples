import {Client} from '@modelcontextprotocol/sdk/client/index.js'
import {StdioClientTransport} from '@modelcontextprotocol/sdk/client/stdio.js'
import {fileURLToPath} from 'node:url'
import {byTitle} from './title.mjs'
import {run} from './workflow.mjs'

// Only render local guidance. Never echo SDK validation details, tool text or arguments.
function recovery(name, params, result) {
  const message = result.isError && result.content?.length === 1 && result.content[0]?.type === 'text'
    ? result.content[0].text : ''
  if (typeof message !== 'string') return 'Check API status, key and request limits.'
  if (message.startsWith('PullPrice HTTP 401.'))
    return 'Check PULLPRICE_KEY in your local environment. Keep it out of chat.'
  if (message.startsWith('PullPrice HTTP 403.')) {
    if (name === 'getBatchHistory' && message.startsWith('PullPrice HTTP 403. Check your batch size.')) {
      const count = new Set(params.tcgplayer_ids).size
      return `Check batch size and history length. Free supports 2 cards and 30 days. See https://api.pull-price.com/agents#history-limits\nEstimate usage at 30 refreshes per month\nnode client.mjs estimate ${count} 30 ${params.days}`
    }
    return 'Check account access before trying again.'
  }
  if (message.startsWith('PullPrice HTTP 429.')) {
    const wait = /^PullPrice HTTP 429\. Wait ([0-9]{1,7}) seconds\.$/.exec(message)
    return wait ? `Wait at least ${Number(wait[1])} seconds before retrying. Check monthly usage.`
      : 'Check monthly usage and rate limits before retrying.'
  }
  if (message.startsWith('PullPrice could not verify this response.'))
    return 'Leave prices blank and check https://api.pull-price.com/v1/status.'
  return 'Check API status, key and request limits.'
}

const args = process.argv.slice(2)
const usage = `node client.mjs estimate PRODUCTS REFRESHES_PER_MONTH DAYS
node client.mjs watch PRODUCT_ID:CARD_UUID[:f-BASE64URL_FINISH] [...] [--max-age-days 0-7 | --days 1-90 [--view summary|observations]]
node client.mjs exact "Exact catalog title" --game CODE [--set CODE] [--number TEXT] [--page 1-20] [--id CARD_UUID [--days 1-90 [--view summary|observations]]]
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
      console.error(name + ' failed. ' + recovery(name, params, result))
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
