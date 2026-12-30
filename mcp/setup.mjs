import {createHash} from 'node:crypto'
import {writeFile} from 'node:fs/promises'

const response = await fetch('https://api.pull-price.com/agents/pullprice-mcp.mjs?version=1.4.1', {
  redirect: 'error', signal: AbortSignal.timeout(15000)
})
if (!response.ok) throw new Error('Server download failed. Check the PullPrice status page.')
const data = await response.bytes()
if (createHash('sha256').update(data).digest('hex') !==
    '01bf60b8e5a8cd3bc2e4e3cdb779abb5cc9b25c08e4ebd59879ef177e8504de5') {
  throw new Error('The download differs from v1.4.1. Check for an updated example.')
}
await writeFile(new URL('pullprice-mcp.mjs', import.meta.url), data, {flag:'wx'})
console.log('Saved PullPrice MCP v1.4.1. Review pullprice-mcp.mjs before running.')
