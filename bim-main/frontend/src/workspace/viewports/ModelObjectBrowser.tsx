import { useEffect, useMemo, useRef, useState } from 'react'
import { Box, ChevronLeft, ChevronRight } from 'lucide-react'
import '../styles/ModelObjectBrowser.css'

export type ModelObjectItem = { entityId: string; name: string; type: string; globalId?: string }
type Props = { items: ModelObjectItem[]; onFocus: (entityId: string) => void }
const PAGE_SIZE = 100

export function ModelObjectBrowser({ items, onFocus }: Props) {
  const [query, setQuery] = useState('')
  const [requestedPage, setPage] = useState(0)
  const list = useRef<HTMLDivElement>(null)
  const matches = useMemo(() => {
    const text = query.trim().toLocaleLowerCase('sv')
    return text ? items.filter(item => `${item.name} ${item.type} ${item.globalId ?? ''}`.toLocaleLowerCase('sv').includes(text)) : items
  }, [items, query])
  const pages = Math.max(1, Math.ceil(matches.length / PAGE_SIZE))
  const page = Math.min(requestedPage, pages - 1)
  const start = page * PAGE_SIZE
  useEffect(() => { if (list.current) list.current.scrollTop = 0 }, [page, query])

  return <aside className="wb-model-objects wb-object-browser" aria-label="Modellobjekt">
    <strong>Modellobjekt</strong>
    <input type="search" placeholder="Sök namn, typ eller GUID" aria-label="Sök modellobjekt" value={query} onChange={event => { setQuery(event.target.value); setPage(0) }} />
    <p className="wb-object-count" role="status">{matches.length} av {items.length} objekt{matches.length > 0 && <> · Visar {start + 1}–{Math.min(start + PAGE_SIZE, matches.length)}</>}</p>
    <div className="wb-object-results" ref={list}>
      {matches.slice(start, start + PAGE_SIZE).map(item => <button type="button" key={item.entityId} onClick={() => onFocus(item.entityId)}>
        <Box size={12} /><span>{item.name}<small>{item.type}</small>{item.globalId && <small className="wb-object-guid">{item.globalId}</small>}</span>
      </button>)}
      {!matches.length && <p>{items.length ? 'Inga objekt matchar sökningen.' : 'Inga modellobjekt laddade.'}</p>}
    </div>
    {pages > 1 && <nav className="wb-object-pages" aria-label="Objektsidor">
      <button type="button" aria-label="Föregående objektsida" disabled={page === 0} onClick={() => setPage(page - 1)}><ChevronLeft size={14} /></button>
      <span>Sida {page + 1} av {pages}</span>
      <button type="button" aria-label="Nästa objektsida" disabled={page === pages - 1} onClick={() => setPage(page + 1)}><ChevronRight size={14} /></button>
    </nav>}
  </aside>
}

export function ObjectProperties({ properties }: { properties?: Record<string, unknown> }) {
  return <>{Object.entries(properties ?? {}).map(([name, value]) => <details key={name}><summary>{name}</summary><pre>{JSON.stringify(value, null, 2)}</pre></details>)}</>
}
