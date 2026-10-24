type Priority = 'background' | 'user-visible'
type Scheduler = { postTask: (run: () => void, options: { priority: Priority; signal: AbortSignal }) => Promise<void> }

/** Cooperative work: selecting a model promotes even an already queued pause. */
export class LoadWork {
  private deadline = 0
  private reschedule?: () => void
  constructor(readonly signal: AbortSignal, private priority: Priority = 'user-visible') {}

  setPriority(priority: Priority) {
    if (priority === this.priority) return
    this.priority = priority
    this.deadline = 0
    this.reschedule?.()
  }

  checkpoint(force = false): Promise<void> | undefined {
    this.signal.throwIfAborted()
    if (!force && performance.now() < this.deadline) return
    return new Promise<void>((resolve, reject) => {
      let timer: ReturnType<typeof setTimeout> | undefined
      let queued: AbortController | undefined
      const cancelQueued = () => { clearTimeout(timer); queued?.abort() }
      const cleanup = () => { cancelQueued(); this.signal.removeEventListener('abort', abort); this.reschedule = undefined }
      const done = () => {
        cleanup()
        this.deadline = performance.now() + (this.priority === 'background' ? 2 : 4)
        resolve()
      }
      const abort = () => { cleanup(); reject(this.signal.reason) }
      const schedule = () => {
        cancelQueued()
        const scheduler = (globalThis as typeof globalThis & { scheduler?: Scheduler }).scheduler
        if (scheduler?.postTask) {
          queued = new AbortController()
          const signal = queued.signal
          void scheduler.postTask(done, { priority: this.priority, signal }).catch(error => {
            if (!signal.aborted) { cleanup(); reject(error) }
          })
        } else timer = setTimeout(done, this.priority === 'background' ? 32 : 0)
      }
      this.reschedule = schedule
      this.signal.addEventListener('abort', abort, { once: true })
      schedule()
    })
  }
}
