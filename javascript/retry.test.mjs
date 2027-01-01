import test from 'node:test'
import assert from 'node:assert/strict'
import { pullprice } from './index.js'
import { readWithBackoff } from './retry.mjs'

const read = signal => pullprice('pp_test_fixture').quotes([517045], { signal })
const throttle = seconds => new Response(null, {
  status: 429,
  headers: seconds === null ? {'X-Quota-Remaining':'0', 'X-Quota-Reset':'2027-02-01T00:00:00Z'} : {'Retry-After':seconds}
})

test('honors the burst floor plus jitter, then backs off and succeeds', async t => {
  const responses = [throttle('8'), throttle('1'), Response.json({data:[{price:null}]})]
  t.mock.method(globalThis, 'fetch', async () => responses.shift())
  const delays = []
  const result = await readWithBackoff(read, {wait: async ms => delays.push(ms), random: () => .5})
  assert.deepEqual(delays, [8250, 2250])
  assert.equal(result.data[0].price, null)
})

test('only three calls, even on persistent throttling', async t => {
  const fetch = t.mock.method(globalThis, 'fetch', async () => throttle('60'))
  await assert.rejects(readWithBackoff(read,{wait:async ms => assert(ms >= 60000 && ms < 60500)}), {status:429})
  assert.equal(fetch.mock.callCount(),3)
})

test('never retries exhausted quota, malformed hints or authentication errors', async t => {
  const responses = [throttle(null),throttle('NaN'),throttle('61'),throttle('-1'),new Response(null,{status:401})]
  const fetch = t.mock.method(globalThis,'fetch',async () => responses.shift())
  for(const status of [429,429,429,429,401]) {
    await assert.rejects(readWithBackoff(read,{wait:async () => assert.fail('unexpected retry')}),{status})
  }
  assert.equal(fetch.mock.callCount(),5)
})

test('caller cancellation during backoff prevents another lookup', async t => {
  const fetch = t.mock.method(globalThis,'fetch',async () => throttle('2'))
  const controller = new AbortController()
  await assert.rejects(readWithBackoff(read,{signal:controller.signal,wait:async () => controller.abort()}),{name:'AbortError'})
  assert.equal(fetch.mock.callCount(),1)
})
