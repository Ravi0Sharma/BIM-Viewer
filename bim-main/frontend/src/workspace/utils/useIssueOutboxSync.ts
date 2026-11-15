import { useEffect } from 'react'
import { flushOutbox, listOutbox } from './issueOutbox'

/** Sends queued new issues in the background; no visible queue UI. */
export function useIssueOutboxSync(buildingId: string, onSent: () => void) {
  useEffect(() => {
    let active = true
    let sent = ''
    const read = async () => {
      const next = (await listOutbox()).filter(item => item.buildingId === buildingId && item.state === 'sent').map(item => item.id).join(',')
      if (active && next !== sent) { sent = next; if (next) onSent() }
    }
    const run = () => { void flushOutbox().then(read).catch(() => {}) }
    const change = () => { void read().catch(() => {}) }
    run()
    const timer = window.setInterval(run, 15000)
    window.addEventListener('online', run); window.addEventListener('issue-outbox-change', change)
    return () => { active = false; clearInterval(timer); window.removeEventListener('online', run); window.removeEventListener('issue-outbox-change', change) }
  }, [buildingId, onSent])
}
