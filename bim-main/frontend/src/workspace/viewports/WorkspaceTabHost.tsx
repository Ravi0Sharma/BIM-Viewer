import { useCallback, useEffect, useRef, useState } from 'react'
import * as api from '../api'
import type { Issue, IssueLocation, Model, ModelViewTarget, ObjectSelection, VisualCapture, WorkspaceDocument, WorkspaceTab } from '../types'
import { issueLocation, modelVersion } from '../types'
import { CompareViewport } from './CompareViewport'
import { ModelViewport } from './ModelViewport'
import { PdfViewport } from './PdfViewport'
import type { AnnotationDraft, Calibration, DrawingAnnotation, Measurement, ModelManifest, PdfPageMetadata, RevisionAlignment } from './types'

type Props = {
  active?: boolean
  onVisualCaptureReady?: (capture: VisualCapture | null) => void
  totalModelCount?: number
  tab: WorkspaceTab; documents: WorkspaceDocument[]; models: Model[]; issues: Issue[]; selectedIssueId: string | null
  visibleModelIds: string[]; levelId: string; restoreLocation: ModelViewTarget | null
  onClearLevelFilter: () => void
  onLoadedVersionsChange?: (versionIds: string[]) => void
  onObjectSelected?: (object: ObjectSelection | null) => void
  onPageChange: (page: number) => void; onPickLocation: (location: IssueLocation, capture?: File) => void; onSelectIssue: (id: string) => void
  onDirtyChange: (dirty: boolean, save?: () => Promise<boolean>) => void
}
type AnnotationWire = Omit<DrawingAnnotation, 'kind'> & { type: DrawingAnnotation['kind'] }
type MeasurementWire = Omit<Measurement, 'kind'> & { type: Measurement['kind']; needsRecalculation?: boolean }
const annotationFromWire = (item: AnnotationWire): DrawingAnnotation => ({ ...item, kind: item.type })
const measurementFromWire = (item: MeasurementWire): Measurement => ({ ...item, kind: item.type, stale: item.needsRecalculation })

async function getPages(versionId: string, signal: AbortSignal): Promise<PdfPageMetadata[]> {
  const response = await fetch(`/api/v1/document-versions/${encodeURIComponent(versionId)}/pages`, { credentials: 'include', signal })
  if (!response.ok) throw new Error(`Kunde inte läsa dokumentets sidinformation (${response.status}).`)
  return response.json()
}

export function WorkspaceTabHost(props: Props) {
  if (props.tab.kind === 'document') return <DocumentHost {...props} tab={props.tab} />
  if (props.tab.kind === 'compare') return <CompareHost {...props} tab={props.tab} />
  const savedVersions = props.restoreLocation ? [props.restoreLocation.modelVersionId, ...(props.restoreLocation.visibleModelVersionIds ?? [])] : []
  const generationId = props.restoreLocation?.indexGenerationId
  return <ModelViewport active={props.active} onVisualCaptureReady={props.onVisualCaptureReady} totalModelCount={props.totalModelCount ?? props.models.length} models={props.models.filter(model => props.visibleModelIds.includes(model.id)).flatMap(model => {
    const version = model.versions.find(item => savedVersions.includes(item.id)) ?? modelVersion(model)
    const pinned = (version?.id === props.restoreLocation?.modelVersionId ? generationId : undefined) ?? version?.indexGenerationId ?? undefined
    return version?.status === 'ready' ? [{ id: version.id, name: model.name || model.title || 'Modell', discipline: model.discipline, manifestUrl: api.modelManifestUrl(version.id, pinned), artifactUrl: pinned ? api.modelArtifactUrl(version.id, pinned) : undefined, manifest: pinned ? undefined : version.manifest as ModelManifest | undefined }] : []
  })} levelId={props.levelId} onClearLevelFilter={props.onClearLevelFilter} onLoadedVersionsChange={props.onLoadedVersionsChange} onObjectSelected={props.onObjectSelected} restoreLocation={props.restoreLocation} selectedIssueId={props.selectedIssueId} issues={props.issues.flatMap(issue => { const location = issueLocation(issue); return location?.kind === 'model' ? [{ id: issue.id, title: issue.title, description: issue.description, status: issue.status, location }] : [] })} onLocationSelected={props.onPickLocation} onIssueSelect={props.onSelectIssue} />
}

function DocumentHost(props: Props & { tab: Extract<WorkspaceTab, { kind: 'document' }> }) {
  const { tab } = props
  const document = props.documents.find(item => item.id === tab.documentId)
  const version = document?.versions.find(item => item.id === tab.versionId)
  const [annotations, setAnnotations] = useState<DrawingAnnotation[]>([])
  const [calibrations, setCalibrations] = useState<Calibration[]>([])
  const [measurements, setMeasurements] = useState<Measurement[]>([])
  const [metadata, setMetadata] = useState<PdfPageMetadata[]>([])
  const [error, setError] = useState('')
  const revisions = useRef(new Map<string, number>())
  const page = tab.page
  useEffect(() => {
    if (version && version.status !== 'ready') return
    const abort = new AbortController(); void getPages(tab.versionId, abort.signal).then(setMetadata).catch(cause => { if (!abort.signal.aborted) setError(cause.message) })
    return () => abort.abort()
  }, [tab.versionId, version?.status, version?.indexStatus])
  useEffect(() => {
    if (version && version.status !== 'ready') return
    let cancelled = false
    setError('')
    void Promise.all([api.getAnnotations<AnnotationWire>(tab.versionId, page), api.getCalibration<Calibration>(tab.versionId, page), api.getMeasurements<MeasurementWire>(tab.versionId, page)]).then(([items, calibration, savedMeasurements]) => {
      if (cancelled) return
      for (const item of items) revisions.current.set(item.id, item.entityRevision ?? 1)
      setAnnotations(items.map(annotationFromWire)); setCalibrations(calibration ? [calibration] : []); setMeasurements(savedMeasurements.map(measurementFromWire))
    }).catch(cause => { if (!cancelled) setError(cause.message) })
    return () => { cancelled = true }
  }, [tab.versionId, page, version?.status, version?.indexStatus])
  const saveAnnotation = useCallback(async (draft: AnnotationDraft) => {
    const saved = await api.saveAnnotation<AnnotationWire>(tab.versionId, draft.page, { clientId: draft.id, type: draft.kind, geometry: draft.geometry, text: draft.text ?? '', color: draft.color ?? '#d8573f' })
    revisions.current.set(saved.id, saved.entityRevision ?? 1)
    return annotationFromWire(saved)
  }, [tab.versionId])
  const deleteAnnotation = useCallback(async (id: string) => { await api.deleteAnnotation(id, revisions.current.get(id) ?? 1); revisions.current.delete(id) }, [])
  if (!metadata.length) return <div className="wb-viewport-message" role={version?.status === 'failed' ? 'alert' : undefined}>{version?.status === 'failed' ? 'Dokumentet kunde inte bearbetas. Öppna Jobb för felinformation eller välj en tidigare färdig revision.' : error || 'Förbereder dokumentets sidor…'}</div>
  return <>{error && <div className="wb-viewport-host-error" role="alert">{error}</div>}<PdfViewport indexGenerationId={version?.indexGenerationId ?? undefined} onVisualCaptureReady={props.active === false ? undefined : props.onVisualCaptureReady} key={tab.versionId} versionId={tab.versionId} fileUrl={api.documentFileUrl(tab.versionId)} title={version ? `${document?.title} · ${version.revision}` : tab.title} initialPage={page} requestId={tab.requestId} highlight={tab.highlight} focusPoint={tab.point} pageMetadata={metadata} annotations={annotations} calibrations={calibrations} measurements={measurements} selectedIssueId={props.selectedIssueId}
    issues={props.issues.flatMap(issue => issue.location?.kind === 'drawing' && issue.location.versionId === tab.versionId ? [{ id: issue.id, title: issue.title, page: issue.location.page, point: issue.location.point }] : [])}
    onPageChange={props.onPageChange} onLocationSelected={props.onPickLocation} onIssueSelect={props.onSelectIssue} onDirtyChange={props.onDirtyChange} onSaveAnnotation={saveAnnotation} onDeleteAnnotation={deleteAnnotation}
    onSaveCalibration={draft => { const { page, ...body } = draft; return api.saveCalibration<Calibration>(tab.versionId, page, body) }}
    onSaveMeasurement={async draft => measurementFromWire(await api.saveMeasurement<MeasurementWire>(tab.versionId, draft.page, { type: draft.kind, points: draft.points, calibrationRevision: draft.calibrationRevision }))} /></>
}

function CompareHost(props: Props & { tab: Extract<WorkspaceTab, { kind: 'compare' }> }) {
  const { tab } = props; const document = props.documents.find(item => item.id === tab.documentId)
  const base = document?.versions.find(item => item.id === tab.baseVersionId); const overlay = document?.versions.find(item => item.id === tab.overlayVersionId)
  const [alignment, setAlignment] = useState<RevisionAlignment | undefined>()
  const [baseMetadata, setBaseMetadata] = useState<PdfPageMetadata[]>([])
  const [overlayMetadata, setOverlayMetadata] = useState<PdfPageMetadata[]>([])
  const [pages, setPages] = useState<[number, number]>([1, 1])
  const [error, setError] = useState('')
  useEffect(() => {
    const abort = new AbortController()
    void Promise.all([getPages(tab.baseVersionId, abort.signal), getPages(tab.overlayVersionId, abort.signal)]).then(([a, b]) => { setBaseMetadata(a); setOverlayMetadata(b) }).catch(cause => { if (!abort.signal.aborted) setError(cause.message) })
    return () => abort.abort()
  }, [tab.baseVersionId, tab.overlayVersionId])
  useEffect(() => {
    let cancelled = false
    void api.getAlignments<RevisionAlignment>(tab.baseVersionId, tab.overlayVersionId, pages[0], pages[1]).then(items => { if (!cancelled) setAlignment(items.at(-1)) }).catch(cause => { if (!cancelled) setError(cause.message) })
    return () => { cancelled = true }
  }, [tab.baseVersionId, tab.overlayVersionId, pages])
  const onPagesChange = useCallback((a: number, b: number) => setPages(previous => previous[0] === a && previous[1] === b ? previous : [a, b]), [])
  return <>{error && <div className="wb-viewport-host-error" role="alert">{error}</div>}<CompareViewport baseVersionId={tab.baseVersionId} baseUrl={api.documentFileUrl(tab.baseVersionId)} baseLabel={`Rev. ${base?.revision ?? 'Bas'}`} overlayVersionId={tab.overlayVersionId} overlayUrl={api.documentFileUrl(tab.overlayVersionId)} overlayLabel={`Rev. ${overlay?.revision ?? 'Överlagring'}`} initialAlignment={alignment} basePageMetadata={baseMetadata} overlayPageMetadata={overlayMetadata} onPagesChange={onPagesChange} onDirtyChange={props.onDirtyChange} onSaveAlignment={draft => {
    const { id: _id, ...body } = draft
    if (body.basePoints && body.overlayPoints) delete (body as Partial<typeof body>).transform
    return api.saveAlignment<RevisionAlignment>(body)
  }} /></>
}
