import test from 'node:test'
import assert from 'node:assert/strict'
import {spawnSync} from 'node:child_process'
import {tmpdir} from 'node:os'
import {fileURLToPath} from 'node:url'
import {isAbsolute} from 'node:path'

const run = (args=[],PATH=process.env.PATH)=>spawnSync(process.execPath,
  [fileURLToPath(new URL('public-config.mjs',import.meta.url)),...args],
  {encoding:'utf8',timeout:20000,cwd:tmpdir(),env:{PATH,PULLPRICE_KEY:'do-not-copy-this'}})

test('generated configuration connects from another directory and omits credentials',()=>{
  const result=run()
  assert.equal(result.status,0,result.stderr)
  assert.doesNotMatch(result.stdout+result.stderr,/do-not-copy-this|PULLPRICE_KEY/)
  const entry=JSON.parse(result.stdout).mcpServers['pullprice-public']
  assert.equal(entry.command,process.execPath)
  assert.deepEqual(entry.args,[fileURLToPath(new URL('public-server.mjs',import.meta.url))])
  assert.deepEqual(Object.keys(entry.env),['PATH'])
  assert.ok(isAbsolute(entry.env.PATH))
})
test('invalid flags and missing Python emit no configuration',()=>{
  for(const result of [run(['--verfy']),run([],tmpdir())]){
    assert.equal(result.status,1)
    assert.equal(result.stdout,'')
    assert.match(result.stderr,/Usage|Check python3/)
  }
})
