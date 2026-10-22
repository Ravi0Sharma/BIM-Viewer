import { useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import type { AnnotationsPlugin, Viewer } from '@xeokit/xeokit-sdk'
import { issueStatusLabel } from '../types'
import type { ModelIssue } from './types'

type Note = ModelIssue & { context: string }
type Props = {
  engine: Viewer; annotations: AnnotationsPlugin; stage: HTMLElement; notes: Note[]; selectedId?: string | null; objectsOpen: boolean
  onSelect?: (id: string) => void
}
function thread(point: number[], x: number, y: number) {
  const [px, py] = point
  const startY = py - 13
  const liftY = startY - 24
  return { start: `M ${px} ${startY} L ${px} ${liftY}`, path: `M ${px} ${liftY} C ${px} ${Math.min(liftY - 70, y + 50)}, ${x} ${y + 65}, ${x} ${y}` }
}

/** Cards stay readable in a scrollable stack; only visible cards get a leader. */
export function ModelNotes({ engine, annotations, stage: modelStage, notes, selectedId, objectsOpen, onSelect }: Props) {
  const list = useRef<HTMLDivElement>(null)
  const [leaders, setLeaders] = useState<{ id: string; path: string; start: string }[]>([])
  const [connection, setConnection] = useState<{ id: string; path: string; start: string } | null>(null)
  const [listTop, setListTop] = useState<number | undefined>()
  useEffect(() => {
    const element = list.current
    if (!element) return
    let previous = ''
    const update = () => {
      const inspector = modelStage.closest('.workspace-canvas')?.querySelector<HTMLElement>('.issue-comment-card')
      const target = inspector && inspector.dataset.issueId === selectedId ? inspector.getBoundingClientRect() : null
      const key = `${target ? [target.left, target.bottom, target.width].join(',') : ''}:${element.scrollTop}:${element.parentElement!.clientWidth}:${element.parentElement!.clientHeight}:` + notes.map(note => {
        const marker = annotations.annotations[note.id]
        return marker ? `${marker.visible}:${marker.canvasPos.join(',')}` : ''
      }).join('|')
      if (key === previous) return
      previous = key
      const stage = element.parentElement!.getBoundingClientRect()
      const bounds = element.getBoundingClientRect()
      const next: { id: string; path: string; start: string }[] = []
      const selectedMarker = selectedId && notes.some(note => note.id === selectedId) ? annotations.annotations[selectedId] : null
      if (target && selectedMarker && target.width) {
        const x = target.left + Math.min(24, target.width / 2) - stage.left
        const y = target.bottom - stage.top
        setConnection({ id: selectedId!, ...(selectedMarker.visible ? thread(selectedMarker.canvasPos, x, y) : { start: '', path: '' }) })
        setListTop(y + 12)
      } else { setConnection(null); setListTop(undefined) }
      for (const card of element.querySelectorAll<HTMLButtonElement>('.wb-model-note')) {
        const id = card.dataset.noteId!
        if (target && id === selectedId) continue
        const marker = annotations.annotations[id]
        if (!marker?.visible || !bounds.height) continue
        const box = card.getBoundingClientRect()
        // A scrolled-out bubble must not leave a line pointing at the edge.
        if (box.top < bounds.top || box.bottom > bounds.bottom) continue
        const x = box.left + Math.min(24, box.width / 2) - stage.left
        const y = box.bottom - stage.top
        const [px, py] = marker.canvasPos
        if (![x, y, px, py].every(Number.isFinite)) continue
        next.push({ id, ...thread(marker.canvasPos, x, y) })
      }
      setLeaders(next)
    }
    const tick = engine.scene.on('tick', update)
    const resize = new ResizeObserver(() => { previous = ''; update() })
    resize.observe(element)
    element.addEventListener('scroll', update)
    update()
    return () => { engine.scene.off(tick); resize.disconnect(); element.removeEventListener('scroll', update) }
  }, [engine, annotations, notes, objectsOpen, selectedId, modelStage, connection?.id, listTop])

  return <>
    {createPortal(<svg className="wb-note-leaders" aria-hidden="true">{leaders.map(leader => <g key={leader.id} data-note-id={leader.id}><path className="wb-note-leader" d={leader.path} /><path className="wb-note-thread-start" d={leader.start} /></g>)}</svg>, modelStage)}
    {connection && createPortal(<svg className="wb-note-selected-connection" aria-hidden="true" data-note-id={connection.id}><path className="wb-note-thread" d={connection.path} /><path className="wb-note-thread-start" d={connection.start} /></svg>, modelStage)}
    <div className="wb-model-notes" ref={list} style={{ top: listTop }} data-expanded={!!connection} aria-label="Anteckningar i visade modeller">
      {notes.map((note, index) => note.id === connection?.id ? null : <button type="button" key={note.id} data-note-id={note.id} className={`wb-model-note${note.id === selectedId ? ' selected' : ''}`} aria-label={`Öppna anteckning: ${note.title}`} aria-pressed={note.id === selectedId} title={note.description || note.title} onClick={() => onSelect?.(note.id)}>
        <span className="wb-note-number">{index + 1}</span><span className="wb-note-text"><strong>{note.title}</strong><small>{note.context}{note.status ? ` · ${issueStatusLabel[note.status]}` : ''}</small></span>
      </button>)}
    </div>
  </>
}
