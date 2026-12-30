import test from 'node:test'
import assert from 'node:assert/strict'
import {mkdtemp,copyFile,writeFile,readFile,rm} from 'node:fs/promises'
import {join} from 'node:path'
import {spawnSync} from 'node:child_process'

const key='pp_test_private_marker'
const pairs=[1,2,3].map(i=>i+':b1b6bda2-caae-44bb-82c8-36b77d75905'+i)
for (const [status,type,retry,expected] of [
  [401,'invalid_key',null,/Check PULLPRICE_KEY/],
  [403,'plan_upgrade_required',null,/^node client.mjs estimate 3 30 45$/m],
  [403,'forbidden',null,/Check account access/],
  [429,'rate_limit_exceeded','61',/at least 61 seconds/],
  [429,'quota_exceeded','61 private_marker',/Check monthly usage and rate limits/],
  [200,'invalid',null,/Leave prices blank/],
  [500,'internal',null,/Check API status/]
]) test('stdio client recovery for '+type,async t=>{
  // Run the actual server and CLI over stdio with offline HTTP responses.
  const dir=await mkdtemp(join(import.meta.dirname,'.client-test-'))
  t.after(()=>rm(dir,{recursive:true,force:true}))
  for (const file of ['client.mjs','workflow.mjs','title.mjs'])
    await copyFile(join(import.meta.dirname,file),join(dir,file))
  const server=await readFile(join(import.meta.dirname,'pullprice-mcp.mjs'),'utf8')
  const mock=`globalThis.fetch=async ()=>{
    console.error('fixture-request')
    return Response.json({error:{type:'${type}',message:process.env.PULLPRICE_KEY}},
      {status:${status}, headers:${JSON.stringify(retry?{'retry-after':retry}:{})}})
  }\n`
  await writeFile(join(dir,'pullprice-mcp.mjs'),mock+server)
  const out=spawnSync(process.execPath,['client.mjs','watch',...pairs,'--days','45'],
    {cwd:dir,timeout:10000,encoding:'utf8',env:{PATH:process.env.PATH,PULLPRICE_KEY:key}})
  assert.equal(out.status,1)
  assert.equal(out.stdout,'')
  assert.match(out.stderr,expected)
  assert.equal(out.stderr.match(/fixture-request/g)?.length,1)
  assert.doesNotMatch(out.stderr,/private_marker|b1b6bda2/)
})
