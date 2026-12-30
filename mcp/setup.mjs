import {createHash} from 'node:crypto'
import {lstat,readFile,writeFile} from 'node:fs/promises'

const target = new URL('pullprice-mcp.mjs', import.meta.url)
const matches = data => createHash('sha256').update(data).digest('hex') ===
  '01bf60b8e5a8cd3bc2e4e3cdb779abb5cc9b25c08e4ebd59879ef177e8504de5'

async function installed() {
  const stat = await lstat(target).catch(error=>{
    if (error.code !== 'ENOENT') throw error
  })
  if (!stat) return false
  if (!stat.isFile() || stat.size > 1024 * 1024 || !matches(await readFile(target))) {
    throw Error('Existing server differs from v1.4.1. Nothing overwritten. Review it and use a fresh checkout.')
  }
  return true
}

if (await installed()) {
  console.log('Verified existing PullPrice MCP v1.4.1. No download needed.')
} else {
  const response = await fetch('https://api.pull-price.com/agents/pullprice-mcp.mjs?version=1.4.1', {
    redirect: 'error', signal: AbortSignal.timeout(15000)
  })
  if (!response.ok) throw new Error('Server download failed. Check the PullPrice status page.')
  const data = await response.bytes()
  if (!matches(data)) throw new Error('The download differs from v1.4.1. Check for an updated example.')
  await writeFile(target, data, {flag:'wx'})
  console.log('Saved PullPrice MCP v1.4.1. Review pullprice-mcp.mjs before running.')
}
