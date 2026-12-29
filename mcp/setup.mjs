import {createHash} from 'node:crypto'
import {writeFile} from 'node:fs/promises'

const response = await fetch('https://api.pull-price.com/agents/pullprice-mcp.mjs?version=1.3.0', {
  redirect: 'error', signal: AbortSignal.timeout(15000)
})
if (!response.ok) throw new Error('Server download failed. Check the PullPrice status page.')
const data = await response.bytes()
if (createHash('sha256').update(data).digest('hex') !==
    '47ebc147e3331df4e29c4678c9f29763842886cb609d2d03a2f748fa59ecaf24') {
  throw new Error('The download differs from v1.3.0. Check for an updated example.')
}
await writeFile(new URL('pullprice-mcp.mjs', import.meta.url), data, {flag:'wx'})
console.log('Saved PullPrice MCP v1.3.0. Review pullprice-mcp.mjs before running.')
