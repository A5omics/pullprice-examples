import {createHash} from 'node:crypto'
import {writeFile} from 'node:fs/promises'

const response = await fetch('https://api.pull-price.com/agents/pullprice-mcp.mjs', {
  redirect: 'error', signal: AbortSignal.timeout(15000)
})
if (!response.ok) throw new Error('Server download failed. Check the PullPrice status page.')
const data = await response.bytes()
if (createHash('sha256').update(data).digest('hex') !==
    '731b41b0c0d9516c787828b05cdc0e44d5df8075d474fcd06d6930ff3c3a5a46') {
  throw new Error('The download differs from v1.2.0. Check for an updated example.')
}
await writeFile(new URL('pullprice-mcp.mjs', import.meta.url), data, {flag:'wx'})
console.log('Saved PullPrice MCP v1.2.0. Review pullprice-mcp.mjs before running.')
