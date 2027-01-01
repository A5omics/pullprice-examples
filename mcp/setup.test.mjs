import test from 'node:test'
import assert from 'node:assert/strict'
import {mkdtemp,copyFile,rm,readdir} from 'node:fs/promises'
import {tmpdir} from 'node:os'
import {join} from 'node:path'
import {pathToFileURL} from 'node:url'

test('setup rejects unreviewed bytes before writing a server',async t=>{
 const dir=await mkdtemp(join(tmpdir(),'pullprice-setup-'))
 t.after(()=>rm(dir,{recursive:true,force:true}))
 const path=join(dir,'setup.mjs')
 await copyFile(new URL('./setup.mjs',import.meta.url),path)
 t.mock.method(globalThis,'fetch',async (url,options)=>{
   assert.equal(url,'https://api.pull-price.com/agents/pullprice-mcp.mjs?version=1.5.0')
   assert.equal(options.redirect,'error')
   return new Response('unexpected download')
 })
 await assert.rejects(import(pathToFileURL(path).href),/differs from v1.5.0/)
 assert.deepEqual(await readdir(dir),['setup.mjs'])
})

test('a changed local server is preserved without downloading',async t=>{
 const dir=await mkdtemp(join(tmpdir(),'pullprice-existing-'))
 t.after(()=>rm(dir,{recursive:true,force:true}))
 const {writeFile,readFile}=await import('node:fs/promises')
 const path=join(dir,'setup.mjs')
 const target=join(dir,'pullprice-mcp.mjs')
 await copyFile(new URL('./setup.mjs',import.meta.url),path)
 await writeFile(target,'locally edited')
 t.mock.method(globalThis,'fetch',async()=>assert.fail('unexpected download'))
 await assert.rejects(import(pathToFileURL(path).href),/Nothing overwritten/)
 assert.equal(await readFile(target,'utf8'),'locally edited')
})
