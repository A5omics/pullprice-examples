import {Client} from '@modelcontextprotocol/sdk/client/index.js'
import {StdioClientTransport} from '@modelcontextprotocol/sdk/client/stdio.js'
import {fileURLToPath} from 'node:url'
import {run} from './workflow.mjs'

const args = process.argv.slice(2)
const key = args.length ? process.env.PULLPRICE_KEY?.trim() : ''
if (args.length && !key) {
  console.error('Set PULLPRICE_KEY in the environment for card search. Omit arguments for estimates.')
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
  const output = await run(async (name, params) => {
    const result = await client.callTool({name, arguments:params})
    if (result.isError || !result.structuredContent) {
      console.error(name + ' failed. Check API status, key and request limits.')
      throw new Error('Tool failed')
    }
    return result.structuredContent
  }, args)
  console.log(JSON.stringify(output, null, 2))
} catch {
  console.error('Usage: node client.mjs [charizard|cloud|nuu] [card-uuid] [30|90] [summary|observations]')
  process.exitCode = 1
} finally {
  await client.close()
}
