import * as api from '../api'
import type { Issue, IssueDraft } from '../types'

export type OutboxState = 'local' | 'waiting' | 'sent' | 'failed'
export type OutboxItem = {
  id: string; buildingId: string; createdAt: number; draft: IssueDraft
  files: { id: string; file: File }[]; state: OutboxState; error?: string; issue?: Issue
}
export const outboxLabels: Record<OutboxState, string> = { local: 'Sparat lokalt', waiting: 'Väntar', sent: 'Skickat', failed: 'Behöver åtgärdas' }
const changed = () => window.dispatchEvent(new Event('issue-outbox-change'))

async function database(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open('bim-issue-outbox', 1)
    request.onupgradeneeded = () => request.result.createObjectStore('items', { keyPath: 'id' })
    request.onsuccess = () => resolve(request.result)
    request.onerror = () => reject(new Error('Kunde inte öppna lokal lagring. Problemet är inte sparat.'))
    request.onblocked = () => reject(new Error('Lokal lagring är låst av en annan flik. Stäng den och försök igen.'))
  })
}
async function transaction<T>(mode: IDBTransactionMode, operation: (store: IDBObjectStore) => IDBRequest<T>): Promise<T> {
  const db = await database()
  try {
    return await new Promise((resolve, reject) => {
      const tx = db.transaction('items', mode)
      const request = operation(tx.objectStore('items'))
      tx.oncomplete = () => resolve(request.result)
      tx.onabort = () => reject(new Error('Kunde inte spara lokalt. Kontrollera ledigt lagringsutrymme; utkastet finns kvar.'))
      tx.onerror = () => reject(tx.error ?? request.error)
    })
  } finally { db.close() }
}
export async function listOutbox(): Promise<OutboxItem[]> {
  return (await transaction('readonly', store => store.getAll()) as OutboxItem[]).sort((a, b) => a.createdAt - b.createdAt)
}
export async function putOutbox(item: OutboxItem) {
  await transaction('readwrite', store => store.put(item)); changed()
}
export async function enqueueIssue(buildingId: string, draft: IssueDraft, files: File[], replaces?: string): Promise<OutboxItem> {
  if (draft.id) throw new Error('Sändkön gäller nya problem. Befintliga problem sparas direkt till servern.')
  const item: OutboxItem = { id: draft.createRequestId, buildingId, draft: structuredClone(draft), files: files.map(file => ({ id: crypto.randomUUID(), file })), state: 'local', createdAt: Date.now() }
  // add, never put: an ambiguous earlier create must keep its original payload.
  if (replaces) {
    await withLock(async () => {
      const previous = (await listOutbox()).find(row => row.id === replaces)
      if (!previous || previous.state !== 'failed' || previous.issue || previous.buildingId !== buildingId) throw new Error('Köposten har ändrats. Öppna sändkön igen innan du sparar.')
      // Both changes commit together, so a quota failure preserves the old files.
      await transaction('readwrite', store => { const added = store.add(item); store.delete(replaces); return added })
    })
  } else await transaction('readwrite', store => store.add(item))
  changed(); return item
}
export async function removeOutbox(id: string) {
  await withLock(async () => { await transaction('readwrite', store => store.delete(id)); changed() })
}
export async function retryOutbox(id: string) {
  await withLock(async () => {
    const item = (await listOutbox()).find(item => item.id === id)
    if (item && item.state !== 'sent') await putOutbox({ ...item, state: 'waiting', error: undefined })
  })
  await flushOutbox()
}

type Transport = {
  save: typeof api.saveIssue; upload: typeof api.uploadAttachment; get: typeof api.getIssue
}
/** Checkpoint every acknowledgement. A lost response replays the same request key. */
export async function sendOutboxItem(item: OutboxItem, persist: (item: OutboxItem) => Promise<void>, transport: Transport = { save: api.saveIssue, upload: api.uploadAttachment, get: api.getIssue }) {
  item.state = 'waiting'; item.error = undefined
  await persist(item)
  try {
    if (!item.issue) { item.issue = await transport.save(item.buildingId, item.draft, AbortSignal.timeout(30000)); await persist(item) }
    while (item.files.length) {
      const next = item.files[0]
      await transport.upload(item.issue.id, next.file, next.id, AbortSignal.timeout(60000))
      item.files = item.files.slice(1)
      await persist(item)
    }
    item.issue = await transport.get(item.issue.id, AbortSignal.timeout(30000))
    item.state = 'sent'; item.error = undefined
  } catch (cause) {
    const retryable = cause instanceof api.ApiError && (cause.status === 0 || cause.status === 408 || cause.status === 429 || cause.status >= 500) || cause instanceof Error && ['AbortError', 'TimeoutError', 'TypeError', 'SyntaxError'].includes(cause.name)
    item.state = retryable ? 'waiting' : 'failed'
    item.error = (cause as Error).message
  }
  await persist(item)
  return item.state
}

// Web Locks serializes tabs. The module promise also coalesces timer/online events.
const withLock = <T>(work: () => Promise<T>): Promise<T> => navigator.locks ? navigator.locks.request('bim-issue-outbox', work) : work()
let running: Promise<void> | undefined
export function flushOutbox(): Promise<void> {
  if (running) return running
  running = withLock(async () => {
    if (!navigator.onLine) return
    for (const item of await listOutbox()) {
      if (!['local', 'waiting'].includes(item.state)) continue
      if (await sendOutboxItem(item, putOutbox) === 'waiting') break
    }
  }).finally(() => { running = undefined })
  return running
}
