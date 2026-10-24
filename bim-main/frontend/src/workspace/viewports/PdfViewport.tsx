import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Document, Page } from 'react-pdf'
import { Check, ChevronLeft, ChevronRight, CircleDot, Hand, MapPin, MessageSquare, MousePointer2, Pencil, Redo2, RotateCw, Ruler, Square, Trash2, Undo2, ZoomIn, ZoomOut } from 'lucide-react'
import 'react-pdf/dist/Page/TextLayer.css'
import { distance, measure, pageMatrix, toPagePoint, toScreenPoint, viewportFor } from './pdf'
import type { PDFPageProxy } from './pdf'
import type { Calibration, DrawingAnnotation, Measurement, PdfViewportProps, Point2 } from './types'
import '../styles/viewports.css'
import { requestId, type VisualCaptureInput } from '../types'

type Tool = 'select' | 'pan' | 'rectangle' | 'freehand' | 'comment' | 'count' | 'erase' | 'calibrate' | 'length' | 'area' | 'perimeter'
type History = { annotation: DrawingAnnotation; action: 'add' | 'delete' }
type Pending = { run: () => Promise<void>; running: boolean }
const tools: [Tool, string, typeof Pencil][] = [['select', 'Välj problemplats', MousePointer2], ['pan', 'Flytta / markera text', Hand], ['rectangle', 'Rektangel', Square], ['freehand', 'Frihand', Pencil], ['comment', 'Kommentar', MessageSquare], ['count', 'Räkna objekt', CircleDot], ['erase', 'Ta bort markering', Trash2], ['calibrate', 'Kalibrera skala', Ruler], ['length', 'Mät längd', Ruler], ['area', 'Mät area', Square], ['perimeter', 'Mät omkrets', Square]]
const escape = (value: string) => value.replace(/[&<>"']/g, char => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[char]!)

export function PdfViewport(props: PdfViewportProps) {
  const { versionId, fileUrl, title, initialPage = 1, onDirtyChange } = props
  const [page, setPage] = useState(initialPage)
  const [pageCount, setPageCount] = useState(0)
  const [pdfPage, setPdfPage] = useState<PDFPageProxy | null>(null)
  const [zoom, setZoom] = useState(.9)
  const [rotation, setRotation] = useState(0)
  const [tool, setTool] = useState<Tool>('select')
  const [annotations, setAnnotations] = useState<DrawingAnnotation[]>(props.annotations ?? [])
  const [calibrations, setCalibrations] = useState<Calibration[]>(props.calibrations ?? [])
  const [measurements, setMeasurements] = useState<Measurement[]>(props.measurements ?? [])
  const [points, setPoints] = useState<Point2[]>([])
  const [comment, setComment] = useState('')
  const [realLength, setRealLength] = useState('1')
  const [unit, setUnit] = useState('m')
  const [error, setError] = useState<string | null>(null)
  const [saveError, setSaveError] = useState<string | null>(null)
  const [pendingCount, setPendingCount] = useState(0)
  const [history, setHistory] = useState<History[]>([])
  const [redo, setRedo] = useState<History[]>([])
  const pageElement = useRef<HTMLDivElement>(null)
  const scrollElement = useRef<HTMLDivElement>(null)
  const drag = useRef<{ start: Point2; scroll?: Point2; pointer: number } | null>(null)
  const ids = useRef(new Map<string, string>())
  const deleted = useRef(new Set<string>())
  const pending = useRef<Pending[]>([])
  const running = useRef<Promise<boolean> | null>(null)
  const mounted = useRef(true)
  const viewport = useMemo(() => pdfPage ? viewportFor(pdfPage, zoom, rotation) : null, [pdfPage, zoom, rotation])
  const captureState = useRef({ pdfPage, page, rotation }); captureState.current = { pdfPage, page, rotation }
  useEffect(() => {
    if (!pdfPage || pdfPage.pageNumber !== page) { props.onVisualCaptureReady?.(null); return }
    const state = captureState.current
    props.onVisualCaptureReady?.(async (): Promise<VisualCaptureInput> => {
      if (!mounted.current || captureState.current.pdfPage !== pdfPage || captureState.current.page !== page || captureState.current.rotation !== rotation || !pageElement.current?.getClientRects().length) throw new Error('PDF-vyn har ändrats. Försök igen från den aktuella sidan.')
      const unitViewport = viewportFor(pdfPage, 1, rotation)
      const raster = viewportFor(pdfPage, Math.min(2, 2048 / Math.max(unitViewport.width, unitViewport.height)), rotation)
      const canvas = document.createElement('canvas'); canvas.width = Math.ceil(raster.width); canvas.height = Math.ceil(raster.height)
      const context = canvas.getContext('2d'); if (!context) throw new Error('Kunde inte skapa sidbilden.')
      await pdfPage.render({ canvasContext: context, viewport: raster, background: '#ffffff' }).promise
      if (!mounted.current || captureState.current.pdfPage !== state.pdfPage || captureState.current.page !== state.page || captureState.current.rotation !== state.rotation || !pageElement.current?.getClientRects().length) throw new Error('PDF-sidan ändrades medan bilden togs. Försök igen.')
      const metadata = props.pageMetadata?.find(item => item.page === page)
      const unrotated = pdfPage.getViewport({ scale: pdfPage.userUnit || 1, rotation: 0 })
      return { kind: 'drawing', captureId: requestId(), capturedAt: new Date().toISOString(), imageDataUrl: canvas.toDataURL('image/png'), models: [], filters: { fullPage: true, annotationsInImage: false }, drawing: { versionId, indexGenerationId: props.indexGenerationId, page, rotation: (pdfPage.rotate + rotation) % 360, crop: [0, 0, metadata?.width ?? unrotated.width, metadata?.height ?? unrotated.height] } }
    })
    return () => props.onVisualCaptureReady?.(null)
  }, [pdfPage, page, rotation, versionId, props.indexGenerationId, props.onVisualCaptureReady, props.pageMetadata])
  const matrix = useMemo(() => pdfPage ? pageMatrix(pdfPage, props.pageMetadata?.find(item => item.page === page)) : null, [pdfPage, props.pageMetadata, page])
  const calibration = calibrations.filter(item => item.page === page).at(-1)
  const screen = (point: Point2) => viewport && matrix ? toScreenPoint(viewport, matrix, point) : point
  const currentAnnotations = annotations.filter(item => item.page === page)
  const hasDraft = points.length > 0 || tool === 'comment' && !!comment.trim()
  const factor = calibration?.metresPerPoint ?? (calibration ? calibration.realLength * ({ m: 1, cm: .01, mm: .001 }[calibration.unit] ?? 1) / distance(calibration.points[0], calibration.points[1]) : null)

  useEffect(() => { mounted.current = true; return () => { mounted.current = false } }, [])
  useEffect(() => { if (initialPage !== page) { setPage(initialPage); setPdfPage(null); setPoints([]); setComment(''); drag.current = null } }, [initialPage])
  useEffect(() => { setAnnotations(previous => [...previous, ...(props.annotations ?? []).filter(item => !previous.some(existing => existing.id === item.id || ids.current.get(existing.id) === item.id) && !deleted.current.has(item.id))]) }, [props.annotations])
  useEffect(() => { if (props.calibrations) setCalibrations(previous => [...previous.filter(item => !props.calibrations!.some(next => next.page === item.page)), ...props.calibrations!]) }, [props.calibrations])
  useEffect(() => { if (props.measurements) setMeasurements(previous => [...previous.filter(item => !props.measurements!.some(next => next.id === item.id)), ...props.measurements!]) }, [props.measurements])

  const flush = useCallback(async (): Promise<boolean> => {
    if (running.current) return running.current
    const operation = (async () => {
      if (mounted.current) setSaveError(null)
      while (pending.current.length) {
        const task = pending.current[0]; task.running = true
        try { await task.run(); pending.current.shift() }
        catch (cause) { task.running = false; if (mounted.current) setSaveError((cause as Error).message); return false }
        finally { if (mounted.current) setPendingCount(pending.current.length) }
      }
      return true
    })()
    running.current = operation
    try { return await operation } finally { running.current = null }
  }, [])
  const queue = (run: () => Promise<void>) => {
    pending.current.push({ run, running: false }); setPendingCount(pending.current.length)
    void flush()
  }
  const saveAll = useCallback(async () => {
    if (hasDraft) return false
    return flush()
  }, [flush, hasDraft])
  useEffect(() => { onDirtyChange?.(pendingCount > 0 || hasDraft, saveAll) }, [pendingCount, hasDraft, saveAll, onDirtyChange])

  function addAnnotation(annotation: DrawingAnnotation) {
    setAnnotations(previous => [...previous, annotation])
    if (!props.onSaveAnnotation) { setSaveError('Sparning är inte ansluten. Markeringen finns bara i denna vy.'); return }
    queue(async () => {
      const saved = await props.onSaveAnnotation!({ ...annotation, id: annotation.id })
      ids.current.set(annotation.id, saved.id)
      deleted.current.delete(saved.id)
    })
  }
  function removeAnnotation(annotation: DrawingAnnotation) {
    if (!props.onDeleteAnnotation) return
    setAnnotations(previous => previous.filter(item => item.id !== annotation.id))
    queue(async () => { const id = ids.current.get(annotation.id) ?? annotation.id; await props.onDeleteAnnotation!(id); deleted.current.add(id) })
  }
  function create(kind: DrawingAnnotation['kind'], geometry: Point2[], text?: string) {
    const annotation = { id: crypto.randomUUID(), kind, page, geometry: { points: geometry }, color: '#d8573f', ...(text ? { text } : {}) }
    addAnnotation(annotation); setHistory(previous => [...previous, { annotation, action: 'add' }]); setRedo([]); setPoints([]); setComment('')
  }
  function deleteItem(annotation: DrawingAnnotation) {
    if (tool !== 'erase' || pendingCount) return
    removeAnnotation(annotation); setHistory(previous => [...previous, { annotation, action: 'delete' }]); setRedo([])
  }
  function historyAction(reverse: boolean) {
    const list = reverse ? history : redo; const item = list.at(-1)
    if (!item || pendingCount) return
    const shouldAdd = reverse ? item.action === 'delete' : item.action === 'add'
    const nextItem = shouldAdd ? { ...item, annotation: { ...item.annotation, id: crypto.randomUUID() } } : item
    if (shouldAdd) addAnnotation(nextItem.annotation)
    else removeAnnotation(item.annotation)
    if (reverse) { setHistory(list.slice(0, -1)); setRedo(previous => [...previous, nextItem]) }
    else { setRedo(list.slice(0, -1)); setHistory(previous => [...previous, nextItem]) }
  }
  function pointerPoint(event: React.PointerEvent): Point2 | null {
    if (!viewport || !matrix || !pageElement.current) return null
    const rect = pageElement.current.getBoundingClientRect()
    return toPagePoint(viewport, matrix, event.clientX - rect.left, event.clientY - rect.top)
  }
  function pointerDown(event: React.PointerEvent<SVGSVGElement>) {
    if (event.button !== 0 || (event.target as Element).closest('[data-issue]')) return
    const point = pointerPoint(event); if (!point) return
    event.currentTarget.setPointerCapture(event.pointerId)
    drag.current = { start: point, pointer: event.pointerId }
    if (tool === 'select') props.onLocationSelected?.({ kind: 'drawing', versionId, page, point })
    else if (['rectangle', 'freehand', 'calibrate', 'length'].includes(tool)) setPoints([point, point])
    else if (tool === 'area' || tool === 'perimeter') setPoints(previous => [...previous, point])
    else if (tool === 'comment') setPoints([point])
    else if (tool === 'count') create('count', [point], String(Math.max(0, ...currentAnnotations.filter(item => item.kind === 'count').map(item => Number(item.text) || 0)) + 1))
  }
  function pointerMove(event: React.PointerEvent<SVGSVGElement>) {
    if (!drag.current || drag.current.pointer !== event.pointerId) return
    const point = pointerPoint(event); if (!point) return
    if (tool === 'freehand') setPoints(previous => [...previous, point])
    else if (['rectangle', 'calibrate', 'length'].includes(tool)) setPoints(previous => [previous[0], point])
  }
  function pointerUp(event: React.PointerEvent<SVGSVGElement>) {
    const start = drag.current?.start; const end = pointerPoint(event); drag.current = null
    if (!start || !end) return
    if (tool === 'rectangle') { if (distance(start, end) > .5) create('rectangle', [start, end]); else setPoints([]) }
    else if (tool === 'freehand') { if (points.length > 2) create('freehand', [...points, end]); else setPoints([]) }
    else if (tool === 'calibrate' || tool === 'length') setPoints([start, end])
  }
  function finishMeasurement() {
    if (!props.onSaveMeasurement || !factor || points.length < (tool === 'length' ? 2 : 3)) return
    const draft = { page, kind: tool as 'length' | 'area' | 'perimeter', points: [...points], calibrationRevision: calibration?.entityRevision }
    setPoints([])
    queue(async () => { const saved = await props.onSaveMeasurement!(draft); if (mounted.current) setMeasurements(previous => [...previous, saved]) })
  }
  function saveCalibration() {
    if (!props.onSaveCalibration || points.length !== 2 || !Number.isFinite(+realLength) || +realLength <= 0 || distance(points[0], points[1]) < .001) return
    const draft = { page, points: [...points], realLength: +realLength, unit, entityRevision: calibration?.entityRevision }
    setPoints([])
    queue(async () => {
      const saved = await props.onSaveCalibration!(draft)
      if (mounted.current) { setCalibrations(previous => [...previous.filter(item => item.page !== page), saved]); setMeasurements(previous => previous.map(item => item.page === page ? { ...item, stale: true } : item)) }
    })
  }
  function changePage(next: number) { if (hasDraft) return; const value = Math.max(1, Math.min(pageCount || next, next)); setPage(value); setPdfPage(null); setPoints([]); props.onPageChange?.(value) }
  const highlightTerms = useMemo(() => (props.highlight ?? '').split(/\s+/).filter(word => word.length > 4).slice(0, 24).map(word => word.toLocaleLowerCase()), [props.highlight])
  const textRenderer = ({ str }: { str: string }) => highlightTerms.some(term => str.toLocaleLowerCase().includes(term)) ? `<mark>${escape(str)}</mark>` : escape(str)
  const polyline = (geometry: Point2[]) => geometry.map(point => screen(point).join(',')).join(' ')

  return <section className="wb-viewport wb-pdf" aria-label={title ?? 'Dokumentvisning'}>
    <div className="wb-viewport-toolbar wb-page-tools" role="toolbar" aria-label="Sidvisning">
      <button title="Föregående sida" aria-label="Föregående sida" onClick={() => changePage(page - 1)} disabled={page <= 1 || hasDraft}><ChevronLeft size={15} /></button>
      <label className="wb-page-input"><input aria-label="Sida" type="number" min="1" max={pageCount || 1} disabled={hasDraft} value={page} onChange={event => changePage(+event.target.value || 1)} /> / {pageCount || '–'}</label>
      <button title="Nästa sida" aria-label="Nästa sida" onClick={() => changePage(page + 1)} disabled={page >= pageCount || hasDraft}><ChevronRight size={15} /></button>
      <span className="wb-toolbar-divider" />
      <button title="Zooma ut" aria-label="Zooma ut" onClick={() => setZoom(value => Math.max(.2, value / 1.2))}><ZoomOut size={15} /></button>
      <span className="wb-zoom-label">{Math.round(zoom * 100)}%</span>
      <button title="Zooma in" aria-label="Zooma in" onClick={() => setZoom(value => Math.min(5, value * 1.2))}><ZoomIn size={15} /></button>
      <button title="Rotera sidan" aria-label="Rotera sidan" onClick={() => setRotation(value => (value + 90) % 360)}><RotateCw size={15} /></button>
      <span className="wb-toolbar-spacer" />
      <button title="Ångra" aria-label="Ångra" disabled={!history.length || !!pendingCount} onClick={() => historyAction(true)}><Undo2 size={15} /></button>
      <button title="Gör om" aria-label="Gör om" disabled={!redo.length || !!pendingCount} onClick={() => historyAction(false)}><Redo2 size={15} /></button>
      <span className={`wb-save-state ${saveError ? 'has-error' : ''}`}>{saveError ? 'Ej sparat' : pendingCount ? 'Sparar…' : 'Sparat'}</span>
    </div>
    <div className="wb-viewport-toolbar wb-drawing-tools" role="toolbar" aria-label="Ritverktyg">{tools.map(([name, label, Icon]) => <button key={name} title={label} aria-label={label} aria-pressed={tool === name} disabled={hasDraft && tool !== name} className={tool === name ? 'active' : ''} onClick={() => { if (tool !== name) { setTool(name); setPoints([]) } }}><Icon size={15} />{['length', 'area', 'perimeter'].includes(name) && <span>{name === 'length' ? 'Längd' : name === 'area' ? 'Area' : 'Omkrets'}</span>}</button>)}</div>
    {saveError && <div className="wb-viewport-error" role="alert">{saveError}<button onClick={() => void flush()}>Försök spara igen</button></div>}
    {error && <div className="wb-viewport-error" role="alert">{error}</div>}
    {(tool === 'comment' || tool === 'calibrate' || ['length', 'area', 'perimeter'].includes(tool)) && <div className="wb-tool-options">
      {tool === 'comment' ? <><input autoFocus placeholder="Skriv kommentar" aria-label="Kommentar" value={comment} onChange={event => setComment(event.target.value)} onKeyDown={event => { if (event.key === 'Enter' && comment.trim() && points.length) create('comment', points, comment.trim()) }} /><button disabled={!comment.trim() || !points.length} onClick={() => create('comment', points, comment.trim())}><Check size={14} /> Lägg till</button></> : tool === 'calibrate' ? <><span>Känd längd</span><input aria-label="Känd längd" type="number" min="0.0001" step="any" value={realLength} onChange={event => setRealLength(event.target.value)} /><select aria-label="Enhet" value={unit} onChange={event => setUnit(event.target.value)}><option value="m">m</option><option value="cm">cm</option><option value="mm">mm</option></select><button onClick={saveCalibration} disabled={points.length !== 2 || +realLength <= 0}>Kalibrera</button><small>Dra mellan två kända punkter.</small></> : <><span>{factor ? `${measure(points, tool as 'length' | 'area' | 'perimeter', factor).toFixed(2)} ${tool === 'area' ? 'm²' : 'm'}` : 'Skala saknas. Kalibrera först.'}</span><button disabled={!factor || points.length < (tool === 'length' ? 2 : 3)} onClick={finishMeasurement}>Spara mått</button>{tool !== 'length' && <small>Klicka polygonens hörn.</small>}</>}
      <button onClick={() => { setPoints([]); setComment('') }}>Avbryt</button>
    </div>}
    <div className={`wb-pdf-scroll ${tool === 'pan' ? 'is-pan' : ''}`} ref={scrollElement} onPointerDown={event => { if (tool !== 'pan' || (event.target as Element).closest('.textLayer')) return; const element = scrollElement.current!; drag.current = { start: [event.clientX, event.clientY], scroll: [element.scrollLeft, element.scrollTop], pointer: event.pointerId }; event.currentTarget.setPointerCapture(event.pointerId) }} onPointerMove={event => { const current = drag.current; if (tool === 'pan' && current?.scroll) { scrollElement.current!.scrollLeft = current.scroll[0] - event.clientX + current.start[0]; scrollElement.current!.scrollTop = current.scroll[1] - event.clientY + current.start[1] } }} onPointerUp={() => { if (tool === 'pan') drag.current = null }}>
      <Document file={fileUrl} loading={<div className="wb-viewport-message">Laddar dokument…</div>} onLoadSuccess={document => { setPageCount(document.numPages); setError(null) }} onLoadError={cause => setError(`Kunde inte öppna dokumentet: ${cause.message}`)}>
        <div className="wb-pdf-page" ref={pageElement} style={viewport ? { width: viewport.width, height: viewport.height } : undefined}>
          <Page pageNumber={page} scale={zoom * (pdfPage?.userUnit || 1)} rotate={pdfPage ? (pdfPage.rotate + rotation) % 360 : undefined} onLoadSuccess={setPdfPage} renderAnnotationLayer={false} customTextRenderer={textRenderer} loading={<div className="wb-viewport-message">Laddar sida…</div>} />
          {viewport && matrix && <svg className={`wb-drawing-overlay ${tool === 'pan' ? 'pass-through' : ''}`} width={viewport.width} height={viewport.height} onPointerDown={pointerDown} onPointerMove={pointerMove} onPointerUp={pointerUp} onPointerCancel={() => { drag.current = null; setPoints([]) }}>
            {currentAnnotations.map(annotation => {
              const geometry = annotation.geometry.points; const first = screen(geometry[0]); const last = screen(geometry.at(-1)!); const color = annotation.color || '#d8573f'
              return <g key={annotation.id} className={tool === 'erase' ? 'erasable' : ''} onPointerDown={event => { if (tool === 'erase') { event.stopPropagation(); deleteItem(annotation) } }}>
                {annotation.kind === 'rectangle' ? <rect x={Math.min(first[0], last[0])} y={Math.min(first[1], last[1])} width={Math.abs(last[0] - first[0])} height={Math.abs(last[1] - first[1])} fill={`${color}18`} stroke={color} strokeWidth="2" /> : annotation.kind === 'freehand' ? <polyline points={polyline(geometry)} fill="none" stroke={color} strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" /> : <><circle cx={first[0]} cy={first[1]} r={annotation.kind === 'count' ? 11 : 7} fill={color} /><text x={first[0] + (annotation.kind === 'count' ? 0 : 14)} y={first[1] + 4} textAnchor={annotation.kind === 'count' ? 'middle' : 'start'} fill={annotation.kind === 'count' ? '#fff' : color} fontSize="12" fontWeight="600">{annotation.text}</text></>}
              </g>
            })}
            {measurements.filter(item => item.page === page).map(item => { const first = screen(item.points[0]); return <g key={item.id} opacity={item.stale ? .5 : 1}><polyline points={polyline(item.kind === 'length' ? item.points : [...item.points, item.points[0]])} stroke="#187e85" strokeWidth="2" fill={item.kind === 'area' ? '#187e8515' : 'none'} /><text x={first[0] + 6} y={first[1] - 8} fill="#11646a" fontSize="12">{item.value.toFixed(2)} {item.unit}{item.stale ? ' · omkalibrerad' : ''}</text></g> })}
            {points.length > 0 && <><polyline points={polyline(tool === 'rectangle' && points.length === 2 ? [points[0], [points[1][0], points[0][1]], points[1], [points[0][0], points[1][1]], points[0]] : points)} fill="none" stroke="#d8573f" strokeWidth="2" strokeDasharray="5 3" />{points.map((point, i) => { const p = screen(point); return <circle key={i} cx={p[0]} cy={p[1]} r="3" fill="#d8573f" /> })}</>}
            {props.focusPoint && <circle cx={screen(props.focusPoint)[0]} cy={screen(props.focusPoint)[1]} r="15" fill="#ecb34835" stroke="#d79a2c" strokeWidth="2" />}
            {(props.issues ?? []).filter(issue => issue.page === page).map(issue => { const p = screen(issue.point); return <g key={issue.id} data-issue={issue.id} role="button" tabIndex={0} aria-label={issue.title} className="wb-svg-pin" onClick={() => props.onIssueSelect?.(issue.id)} onKeyDown={event => { if (event.key === 'Enter' || event.key === ' ') props.onIssueSelect?.(issue.id) }}><title>{issue.title}</title><circle cx={p[0]} cy={p[1]} r={props.selectedIssueId === issue.id ? 14 : 11} fill="#d65342" stroke="#fff" strokeWidth="3" /><text x={p[0]} y={p[1] + 4} fill="#fff" textAnchor="middle" fontSize="12">!</text></g> })}
          </svg>}
        </div>
      </Document>
    </div>
    <footer className="wb-viewport-footer"><span>{title} · sida {page}</span><span className="wb-tool-hint">{factor ? 'Skala kalibrerad' : 'Kalibrera sidan för verkliga mått'}</span><span>{currentAnnotations.filter(item => item.kind === 'count').length} räknade objekt · {currentAnnotations.length} markeringar</span></footer>
  </section>
}
