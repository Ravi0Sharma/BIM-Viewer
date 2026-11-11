import { useEffect, useState } from 'react'
import { flushOutbox, listOutbox, outboxLabels, removeOutbox, retryOutbox, type OutboxItem } from '../utils/issueOutbox'
import type { Issue } from '../types'
import '../styles/IssueOutbox.css'

export function IssueOutbox({ buildingId, onSent, onOpen, onRecover }: { buildingId: string; onSent: () => void; onOpen: (issue: Issue) => void; onRecover?: (item: OutboxItem) => void }) {
  const [items, setItems] = useState<OutboxItem[]>([])
  const [error, setError] = useState('')
  useEffect(() => {
    let active = true
    let sent = ''
    const read = async () => {
      try {
        const all = await listOutbox()
        if (!active) return
        setItems(all.filter(item => item.buildingId === buildingId))
        const next = all.filter(item => item.buildingId === buildingId && item.state === 'sent').map(item => item.id).join(',')
        if (next !== sent) { sent = next; if (next) onSent() }
      } catch (cause) { if (active) setError((cause as Error).message) }
    }
    const run = () => { void read(); void flushOutbox().then(read).catch(cause => { if (active) setError((cause as Error).message) }) }
    const change = () => { void read() }
    run()
    const timer = window.setInterval(run, 15000)
    window.addEventListener('online', run); window.addEventListener('issue-outbox-change', change)
    return () => { active = false; clearInterval(timer); window.removeEventListener('online', run); window.removeEventListener('issue-outbox-change', change) }
  }, [buildingId, onSent])
  const act = (action: Promise<void>) => { setError(''); void action.catch(cause => setError((cause as Error).message)) }
  if (!items.length && !error) return null
  return <details className="issue-outbox" open><summary>Sändkö · {items.filter(item => item.state !== 'sent').length} kvar</summary>
    {error && <p role="alert">{error}</p>}
    <ul>{items.map(item => <li key={item.id}><strong>{item.draft.title}</strong> <span role="status">{outboxLabels[item.state]}</span>
      {item.state !== 'sent' && <small> · {item.files.length} bilagor kvar · sparat i denna webbläsare</small>}
      {item.error && <p>{item.error}</p>}
      {item.state === 'failed' && onRecover && <button className="text-button" onClick={() => onRecover(item)}>Öppna för åtgärd</button>}
      {item.state === 'sent' && item.issue ? <button className="text-button" onClick={() => onOpen(item.issue!)}>Öppna problem</button> : <button className="text-button" onClick={() => act(retryOutbox(item.id))}>Försök igen</button>}
      <button className="text-button" onClick={() => { if (item.state === 'sent' || window.confirm('Ta bort den lokala posten och dess oskickade bilagor? Eventuellt redan skickat innehåll finns kvar på servern.')) act(removeOutbox(item.id)) }}>{item.state === 'sent' ? 'Dölj kvitto' : 'Ta bort lokalt'}</button>
    </li>)}</ul>
  </details>
}
