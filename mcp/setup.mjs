import {createHash} from 'node:crypto'
import {writeFile} from 'node:fs/promises'

const response = await fetch('https://api.pull-price.com/agents/pullprice-mcp.mjs?version=1.4.0', {
  redirect: 'error', signal: AbortSignal.timeout(15000)
})
if (!response.ok) throw new Error('Server download failed. Check the PullPrice status page.')
const data = await response.bytes()
if (createHash('sha256').update(data).digest('hex') !==
    '294059d9ff91f7a67837c93b81a311cffd974499563134bba6de1f92e8726aa7') {
  throw new Error('The download differs from v1.4.0. Check for an updated example.')
}
await writeFile(new URL('pullprice-mcp.mjs', import.meta.url), data, {flag:'wx'})
console.log('Saved PullPrice MCP v1.4.0. Review pullprice-mcp.mjs before running.')
