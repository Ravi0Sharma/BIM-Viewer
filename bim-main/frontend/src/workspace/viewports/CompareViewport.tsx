import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Document, Page } from 'react-pdf'
import { RotateCcw, Save, ScanLine, ZoomIn, ZoomOut } from 'lucide-react'
import { distance, pageMatrix, toPagePoint, toScreenPoint, transformPoint, viewportFor } from './pdf'
import type { PDFPageProxy } from './pdf'
import type { AlignmentTransform, CompareViewportProps, Point2, RevisionAlignment } from './types'
import '../styles/viewports.css'

const IDENTITY: AlignmentTransform = { translation: [0, 0], rotation: 0, scale: 1 }
export function alignReferencePoints(base: Point2[], overlay: Point2[]): AlignmentTransform {
  const baseLength = distance(base[0], base[1]); const overlayLength = distance(overlay[0], overlay[1])
  if (baseLength < .001 || overlayLength < .001) throw new Error('Referenspunkterna måste ligga på olika platser.')
  const rotation = Math.atan2(base[1][1] - base[0][1], base[1][0] - base[0][0]) - Math.atan2(overlay[1][1] - overlay[0][1], overlay[1][0] - overlay[0][0])
  const scale = baseLength / overlayLength
  const first = transformPoint(overlay[0], { translation: [0, 0], rotation, scale })
  return { translation: [base[0][0] - first[0], base[0][1] - first[1]], rotation, scale }
}

export function CompareViewport(props: CompareViewportProps) {
  const initial = props.initialAlignment
  const [basePage, setBasePage] = useState(initial?.basePage ?? 1)
  const [overlayPage, setOverlayPage] = useState(initial?.overlayPage ?? 1)
  const [basePages, setBasePages] = useState(0)
  const [overlayPages, setOverlayPages] = useState(0)
  const [basePdf, setBasePdf] = useState<PDFPageProxy | null>(null)
  const [overlayPdf, setOverlayPdf] = useState<PDFPageProxy | null>(null)
  const [transform, setTransform] = useState<AlignmentTransform>(initial?.transform ?? IDENTITY)
  const [opacity, setOpacity] = useState(initial?.opacity ?? .5)
  const [zoom, setZoom] = useState(.8)
  const [referenceMode, setReferenceMode] = useState(false)
  const [basePoints, setBasePoints] = useState<Point2[]>(initial?.basePoints ?? [])
  const [overlayPoints, setOverlayPoints] = useState<Point2[]>(initial?.overlayPoints ?? [])
  const [dirty, setDirty] = useState(false)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const revision = useRef(0)
  const savedEntityRevision = useRef(initial?.entityRevision)
  const baseViewport = useMemo(() => basePdf ? viewportFor(basePdf, zoom) : null, [basePdf, zoom])
  const overlayViewport = useMemo(() => overlayPdf ? viewportFor(overlayPdf, zoom) : null, [overlayPdf, zoom])
  const baseMatrix = useMemo(() => basePdf ? pageMatrix(basePdf, props.basePageMetadata?.find(item => item.page === basePage)) : null, [basePdf, basePage, props.basePageMetadata])
  const overlayMatrix = useMemo(() => overlayPdf ? pageMatrix(overlayPdf, props.overlayPageMetadata?.find(item => item.page === overlayPage)) : null, [overlayPdf, overlayPage, props.overlayPageMetadata])
  const changed = () => { revision.current++; setDirty(true); setError(null) }
  const updateTransform = (next: AlignmentTransform) => { setTransform(next); setBasePoints([]); setOverlayPoints([]); changed() }
  useEffect(() => {
    if (!props.initialAlignment || dirty) return
    const alignment = props.initialAlignment
    setBasePage(alignment.basePage); setOverlayPage(alignment.overlayPage); setTransform(alignment.transform ?? IDENTITY)
    setBasePoints(alignment.basePoints ?? []); setOverlayPoints(alignment.overlayPoints ?? []); setOpacity(alignment.opacity ?? .5)
    savedEntityRevision.current = alignment.entityRevision
  }, [props.initialAlignment])
  const save = useCallback(async (): Promise<boolean> => {
    if (!props.onSaveAlignment || referenceMode) { setError(referenceMode ? 'Slutför inpassningen med två punkter per ritning.' : 'Sparning är inte ansluten.'); return false }
    const generation = revision.current
    const draft: RevisionAlignment = { baseVersionId: props.baseVersionId, basePage, overlayVersionId: props.overlayVersionId, overlayPage, transform,
      ...(basePoints.length === 2 && overlayPoints.length === 2 ? { basePoints, overlayPoints } : {}), opacity, entityRevision: savedEntityRevision.current }
    setSaving(true); setError(null)
    try {
      const saved = await props.onSaveAlignment(draft); savedEntityRevision.current = saved.entityRevision
      if (generation === revision.current) setDirty(false)
      return true
    } catch (cause) { setError((cause as Error).message); return false }
    finally { setSaving(false) }
  }, [props.onSaveAlignment, props.baseVersionId, props.overlayVersionId, basePage, overlayPage, transform, basePoints, overlayPoints, opacity, referenceMode])
  useEffect(() => props.onDirtyChange?.(dirty, save), [dirty, save, props.onDirtyChange])
  useEffect(() => { props.onPagesChange?.(basePage, overlayPage) }, [basePage, overlayPage])

  // Solve screenBase * alignment * inverse(screenOverlay), retaining intrinsic
  // page rotations, crop offsets and UserUnit for both independent revisions.
  const overlayCss = useMemo(() => {
    if (!baseViewport || !overlayViewport || !baseMatrix || !overlayMatrix) return 'none'
    const project = (point: Point2) => toScreenPoint(baseViewport, baseMatrix, transformPoint(toPagePoint(overlayViewport, overlayMatrix, point[0], point[1]), transform))
    const origin = project([0, 0]); const x = project([1, 0]); const y = project([0, 1])
    return `matrix(${x[0] - origin[0]},${x[1] - origin[1]},${y[0] - origin[0]},${y[1] - origin[1]},${origin[0]},${origin[1]})`
  }, [baseViewport, overlayViewport, baseMatrix, overlayMatrix, transform])

  function pickReference(event: React.PointerEvent<SVGSVGElement>, side: 'base' | 'overlay') {
    if (!referenceMode) return
    const viewport = side === 'base' ? baseViewport : overlayViewport; const matrix = side === 'base' ? baseMatrix : overlayMatrix
    if (!viewport || !matrix) return
    const rect = event.currentTarget.getBoundingClientRect(); const point = toPagePoint(viewport, matrix, event.clientX - rect.left, event.clientY - rect.top)
    const set = side === 'base' ? setBasePoints : setOverlayPoints
    set(previous => previous.length >= 2 ? [point] : [...previous, point]); changed()
  }
  function finishAlignment() {
    try { setTransform(alignReferencePoints(basePoints, overlayPoints)); setReferenceMode(false); changed() }
    catch (cause) { setError((cause as Error).message) }
  }
  function changePage(side: 'base' | 'overlay', value: number) {
    if (dirty || saving) return
    if (side === 'base') { setBasePage(Math.max(1, Math.min(basePages || 1, value || 1))); setBasePdf(null) }
    else { setOverlayPage(Math.max(1, Math.min(overlayPages || 1, value || 1))); setOverlayPdf(null) }
    setTransform(IDENTITY); setBasePoints([]); setOverlayPoints([]); setReferenceMode(false); setError(null); savedEntityRevision.current = undefined
  }
  function renderSide(side: 'base' | 'overlay') {
    const isBase = side === 'base'; const viewport = isBase ? baseViewport : overlayViewport; const matrix = isBase ? baseMatrix : overlayMatrix
    const points = isBase ? basePoints : overlayPoints
    return <div className={`wb-compare-layer ${side}`} style={!isBase && !referenceMode ? { position: 'absolute', inset: 0, opacity, transform: overlayCss, transformOrigin: '0 0', width: overlayViewport?.width, height: overlayViewport?.height } : { width: viewport?.width, height: viewport?.height }}>
      <Document file={isBase ? props.baseUrl : props.overlayUrl} onLoadSuccess={document => isBase ? setBasePages(document.numPages) : setOverlayPages(document.numPages)} onLoadError={cause => setError(cause.message)} loading={<div className="wb-viewport-message">Laddar revision…</div>}>
        <Page pageNumber={isBase ? basePage : overlayPage} scale={zoom * ((isBase ? basePdf : overlayPdf)?.userUnit || 1)} onLoadSuccess={isBase ? setBasePdf : setOverlayPdf} renderTextLayer={false} renderAnnotationLayer={false} />
      </Document>
      {referenceMode && viewport && matrix && <svg className="wb-drawing-overlay" width={viewport.width} height={viewport.height} onPointerDown={event => pickReference(event, side)}>{points.map((point, index) => { const projected = toScreenPoint(viewport, matrix, point); return <g key={index}><circle cx={projected[0]} cy={projected[1]} r="11" fill="#d65342" stroke="#fff" strokeWidth="2" /><text x={projected[0]} y={projected[1] + 4} textAnchor="middle" fill="#fff" fontSize="12">{index + 1}</text></g> })}</svg>}
    </div>
  }

  return <section className="wb-viewport wb-compare" aria-label="Revisionsjämförelse">
    <div className="wb-viewport-toolbar wb-compare-navigation" role="toolbar" aria-label="Jämförelsevisning"><span className="wb-compare-label" title={`Basrevision: ${props.baseLabel}`}><i className="base" />{props.baseLabel}</span><span>överlagras med</span><span className="wb-compare-label" title={`Överlagring: ${props.overlayLabel}`}><i className="overlay" />{props.overlayLabel}</span><span className="wb-toolbar-spacer" /><button aria-label="Zooma ut" onClick={() => setZoom(value => Math.max(.2, value / 1.2))}><ZoomOut size={15} /></button><span>{Math.round(zoom * 100)}%</span><button aria-label="Zooma in" onClick={() => setZoom(value => Math.min(4, value * 1.2))}><ZoomIn size={15} /></button><button disabled={saving || !dirty} onClick={() => void save()}><Save size={14} />{saving ? 'Sparar…' : dirty ? 'Spara inpassning' : 'Sparat'}</button></div>
    <div className="wb-tool-options wb-compare-controls" role="toolbar" aria-label="Inpassningsverktyg">
      <label title={dirty ? 'Spara inpassningen före sidbyte' : undefined}>Bassida<input aria-label="Bassida" type="number" min="1" max={basePages || 1} disabled={dirty || saving} value={basePage} onChange={event => changePage('base', +event.target.value)} /></label>
      <label title={dirty ? 'Spara inpassningen före sidbyte' : undefined}>Överlagringssida<input aria-label="Överlagringssida" type="number" min="1" max={overlayPages || 1} disabled={dirty || saving} value={overlayPage} onChange={event => changePage('overlay', +event.target.value)} /></label>
      <label>Transparens<input aria-label="Transparens" type="range" min="0" max="1" step=".01" value={opacity} onChange={event => { setOpacity(+event.target.value); changed() }} /></label>
      <label>X<input aria-label="Förskjutning X" type="number" step="1" value={+transform.translation[0].toFixed(3)} onChange={event => updateTransform({ ...transform, translation: [+event.target.value, transform.translation[1]] })} /></label>
      <label>Y<input aria-label="Förskjutning Y" type="number" step="1" value={+transform.translation[1].toFixed(3)} onChange={event => updateTransform({ ...transform, translation: [transform.translation[0], +event.target.value] })} /></label>
      <label>Rotation °<input aria-label="Rotation grader" type="number" step=".1" value={+(transform.rotation * 180 / Math.PI).toFixed(3)} onChange={event => updateTransform({ ...transform, rotation: +event.target.value * Math.PI / 180 })} /></label>
      <label>Skala<input aria-label="Skala" type="number" min=".001" step=".01" value={+transform.scale.toFixed(4)} onChange={event => { if (+event.target.value > 0) updateTransform({ ...transform, scale: +event.target.value }) }} /></label>
      <button onClick={() => { setReferenceMode(!referenceMode); setBasePoints([]); setOverlayPoints([]) }} className={referenceMode ? 'active' : ''}><ScanLine size={14} />Referenspunkter</button>
      <button aria-label="Återställ inpassning" onClick={() => updateTransform(IDENTITY)}><RotateCcw size={14} /></button>
    </div>
    {error && <div className="wb-viewport-error" role="alert">{error}</div>}
    {referenceMode && <div className="wb-tool-options"><span>Välj samma två punkter i båda revisionerna, i samma ordning.</span><span>Bas {basePoints.length}/2 · Överlagring {overlayPoints.length}/2</span><button disabled={basePoints.length !== 2 || overlayPoints.length !== 2} onClick={finishAlignment}>Passa in</button></div>}
    <div className={`wb-compare-scroll ${referenceMode ? 'reference-mode' : ''}`}>
      {referenceMode ? <><div><div className="wb-compare-side-title">{props.baseLabel}</div>{renderSide('base')}</div><div><div className="wb-compare-side-title">{props.overlayLabel}</div>{renderSide('overlay')}</div></> : <div className="wb-compare-stage" style={{ width: baseViewport?.width, height: baseViewport?.height }}>{renderSide('base')}{renderSide('overlay')}</div>}
    </div>
    <footer className="wb-viewport-footer"><span>Bas: {props.baseLabel}, sida {basePage} · Överlagring: {props.overlayLabel}, sida {overlayPage}</span><span>{dirty ? 'Osparad inpassning' : 'Inpassning sparad'}</span></footer>
  </section>
}
