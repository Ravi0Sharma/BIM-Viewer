import { afterEach, describe, expect, it, vi } from 'vitest'
import { LoadWork } from '../../viewports/loadWork'

afterEach(() => { vi.unstubAllGlobals(); vi.useRealTimers() })

describe('cooperative loading priority', () => {
  it('promotes an already queued background pause without restarting work', async () => {
    const tasks: { priority: string; signal: AbortSignal; run: () => void }[] = []
    vi.stubGlobal('scheduler', { postTask: (run: () => void, { priority, signal }: { priority: string; signal: AbortSignal }) => new Promise<void>((resolve, reject) => {
      tasks.push({ priority, signal, run: () => { run(); resolve() } })
      signal.addEventListener('abort', () => reject(signal.reason), { once: true })
    }) })
    const work = new LoadWork(new AbortController().signal, 'background')
    const pending = work.checkpoint(true)
    work.setPriority('user-visible')
    expect(tasks.map(task => task.priority)).toEqual(['background', 'user-visible'])
    expect(tasks[0].signal.aborted).toBe(true)
    tasks[1].run()
    await pending
  })

  it('wakes the timer fallback on promotion and rejects a cancelled wait', async () => {
    vi.stubGlobal('scheduler', undefined); vi.useFakeTimers()
    const abort = new AbortController()
    const work = new LoadWork(abort.signal, 'background')
    let resumed = false
    const pending = work.checkpoint(true)!.then(() => { resumed = true })
    await vi.advanceTimersByTimeAsync(1)
    expect(resumed).toBe(false)
    work.setPriority('user-visible')
    await vi.advanceTimersByTimeAsync(1); await pending
    expect(resumed).toBe(true)
    const cancelled = work.checkpoint(true)!
    const rejection = expect(cancelled).rejects.toMatchObject({ name: 'AbortError' })
    abort.abort(); await rejection
    expect(vi.getTimerCount()).toBe(0)
  })
})
