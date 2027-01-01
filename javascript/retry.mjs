// Wrap one read-only SDK request. Do not stack retry loops or write operations.
import { setTimeout as sleep } from 'node:timers/promises'

export async function readWithBackoff(read, { signal, wait = sleep, random = Math.random } = {}) {
  const deadline = AbortSignal.timeout(90_000)
  const stop = signal ? AbortSignal.any([signal, deadline]) : deadline
  for (let attempt = 0; ; attempt++) {
    stop.throwIfAborted()
    try {
      return await read(stop)
    } catch (error) {
      const hint = error?.retryAfter
      // PullPrice sends a seconds hint on burst throttles. A monthly quota
      // rejection has no hint and must not consume the retry budget.
      if (stop.aborted || attempt >= 2 || error?.status !== 429 ||
          typeof hint !== 'string' || !/^[0-9]{1,2}$/.test(hint) || Number(hint) > 60) {
        throw error
      }
      const floor = Math.max(Number(hint), 2 ** attempt) * 1000
      const jitter = Math.floor(random() * 500)
      await wait(floor + jitter, undefined, { signal: stop })
    }
  }
}
