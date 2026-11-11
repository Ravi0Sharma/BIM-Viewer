import { useCallback, useEffect, useRef, useState } from 'react'
import { Box, Building2, ChevronDown, ChevronRight, Columns2, FileText, LoaderCircle, MapPin, PanelLeft, Plus, RefreshCw, SearchCheck, Upload, X } from 'lucide-react'
import { ObjectReviewPanel } from './components/ObjectReviewPanel'
import type { ReviewOverlay, ReviewRequest, ReviewRow } from './reviewTypes'
import { ChatPanel } from './components/ChatPanel'
import { LibraryPanel } from './components/LibraryPanel'
import { BuildingOverview } from './components/BuildingOverview'
import type { OutboxItem } from './utils/issueOutbox'
import { IssueOutbox } from './components/IssueOutbox'
import { IssueEditor, IssueInspector } from './components/IssuePanel'
import { Dialog, ReviewDialog, UploadDialog } from './components/Dialogs'
import { LazyViewport } from './components/LazyViewport'
import { EvidenceDialog } from './components/EvidenceDialog'
import { VisualEvidenceDialog } from './components/VisualEvidenceDialog'
import * as api from './api'
import { currentVersion, issueLocation, isEntitySource, isModelSource, isVisualSource, requestId, type VisualSource, type Building, type ChatSource, type EntitySource, type Issue, type IssueDraft, type IssueLocation, type Model, type ModelViewTarget, type ModelSource, type ObjectSelection, type Source, type Workspace, type WorkspaceDocument, type WorkspaceTab } from './types'

const modelTab: WorkspaceTab = { id: 'model', kind: 'model', title: 'Samordnad modell' }
const loadWorkspaceTabHost = () => import('./viewports/WorkspaceTabHost').then(module => ({ default: module.WorkspaceTabHost }))
type Dirty = { dirty: boolean; save?: () => Promise<boolean> }
type PendingAction = { action: () => void; keys: string[] }
function readSetting(key: string, fallback: string) { try { return localStorage.getItem(key) ?? fallback } catch { return fallback } }
function writeSetting(key: string, value: string) { try { localStorage.setItem(key, value) } catch { /* Storage is optional. */ } }
function snapshotDraft(issue: Issue): IssueDraft { return { id: issue.id, title: issue.title, description: issue.description, status: issue.status, location: structuredClone(issueLocation(issue)), sources: structuredClone(issue.sources), entityRevision: issue.entityRevision, createRequestId: requestId() } }

export function WorkspaceApp() {
  const [buildings, setBuildings] = useState<Building[]>([]); const [buildingId, setBuildingId] = useState('')
  const [libraryRequest, setLibraryRequest] = useState(0)
  const [librarySection, setLibrarySection] = useState<'documents' | 'issues' | 'jobs'>('documents')
  const [surface, setSurface] = useState<'overview' | 'workspace'>('workspace')
  useEffect(() => { document.getElementById(surface === 'overview' ? 'building-overview-heading' : 'building-overview-toggle')?.focus() }, [surface])
  const [workspace, setWorkspace] = useState<Workspace | null>(null); const [loading, setLoading] = useState(true)
  const [error, setError] = useState(''); const [libraryOpen, setLibraryOpen] = useState(!window.matchMedia('(max-width: 960px)').matches && readSetting('bim.libraryOpen', 'false') === 'true')
  const [tabs, setTabs] = useState<WorkspaceTab[]>([modelTab]); const [activeTabId, setActiveTabId] = useState('model')
  const tabsRef = useRef(tabs); tabsRef.current = tabs
  const [selectedIssueId, setSelectedIssueId] = useState<string | null>(null); const [editor, setEditor] = useState<{ key: string; draft: IssueDraft; files?: File[]; outboxItem?: OutboxItem } | null>(null)
  const [pickedCapture, setPickedCapture] = useState<File | null>(null)
  const [pickedLocation, setPickedLocation] = useState<IssueLocation | null>(null); const [pickEpoch, setPickEpoch] = useState(0)
  const [objectReviewOpen, setObjectReviewOpen] = useState(false)
  const [objectReviewRequest, setObjectReviewRequest] = useState<ReviewRequest | null>(null)
  const [reviewOverlay, setReviewOverlay] = useState<ReviewOverlay | null>(null)
  const [reviewFocus, setReviewFocus] = useState<ReviewRow | null>(null)
  const [restoreLocation, setRestoreLocation] = useState<ModelViewTarget | null>(null)
  const [selectedObject, setSelectedObject] = useState<ObjectSelection | null>(null)
  const [evidenceSource, setEvidenceSource] = useState<EntitySource | ModelSource | null>(null)
  const [visualSource, setVisualSource] = useState<VisualSource | null>(null)
  const [sourceModel, setSourceModel] = useState<Model | null>(null)
  const [actuallyLoadedModelVersionIds, setActuallyLoadedModelVersionIds] = useState<string[]>([])
  const [visibleModelIds, setVisibleModelIds] = useState<string[]>([]); const [levelId, setLevelId] = useState(''); const [discipline, setDiscipline] = useState('')
  const [upload, setUpload] = useState<{ document?: WorkspaceDocument; model?: boolean; initialKind?: WorkspaceDocument['kind']; initialLevelId?: string } | null>(null); const [reviewOpen, setReviewOpen] = useState(false)
  const uploadRef = useRef(upload); uploadRef.current = upload
  const [compareDocument, setCompareDocument] = useState<WorkspaceDocument | null>(null)
  const [newBuildingOpen, setNewBuildingOpen] = useState(false); const [newBuildingName, setNewBuildingName] = useState('')
  const [capabilities, setCapabilities] = useState<api.Capabilities | null>(null)
  const knownModelIds = useRef(new Set<string>())
  const [processing, setProcessing] = useState(false); const [seedBusy, setSeedBusy] = useState(false)
  const [chatWidth, setChatWidth] = useState(Number(readSetting('bim.chatWidth', '360')))
  const dirty = useRef(new Map<string, Dirty>()); const [dirtyEpoch, setDirtyEpoch] = useState(0)
  const [pendingAction, setPendingAction] = useState<PendingAction | null>(null); const [guardError, setGuardError] = useState(''); const [guardBusy, setGuardBusy] = useState(false)
  const workspaceEpoch = useRef(0); const activeBuilding = useRef(buildingId); activeBuilding.current = buildingId
  const modelVersionsLoaded = useCallback((versionIds: string[]) => {
    // A viewport from the previous building may finish cleanup after the selection changes.
    if (activeBuilding.current !== workspace?.building.id) return
    setActuallyLoadedModelVersionIds(previous => previous.length === versionIds.length && previous.every((id, index) => id === versionIds[index]) ? previous : versionIds)
  }, [workspace?.building.id])
  const shell = useRef<HTMLDivElement>(null); const dirtyCallbacks = useRef(new Map<string, (value: boolean, save?: () => Promise<boolean>) => void>())
  const dirtyCallback = (key: string) => {
    if (!dirtyCallbacks.current.has(key)) dirtyCallbacks.current.set(key, (value, save) => { const previous = dirty.current.get(key); dirty.current.set(key, { dirty: value, save }); if (previous?.dirty !== value) setDirtyEpoch(epoch => epoch + 1) })
    return dirtyCallbacks.current.get(key)!
  }
  const editorDirty = useCallback((value: boolean, save?: () => Promise<boolean>) => { const previous = dirty.current.get('issue-editor'); dirty.current.set('issue-editor', { dirty: value, save }); if (previous?.dirty !== value) setDirtyEpoch(epoch => epoch + 1) }, [])
  const hasDirty = [...dirty.current.values()].some(item => item.dirty)
  useEffect(() => { if (!hasDirty) return; const beforeUnload = (event: BeforeUnloadEvent) => { event.preventDefault(); event.returnValue = '' }; window.addEventListener('beforeunload', beforeUnload); return () => window.removeEventListener('beforeunload', beforeUnload) }, [hasDirty, dirtyEpoch])
  useEffect(() => { writeSetting('bim.libraryOpen', String(libraryOpen)) }, [libraryOpen])
  useEffect(() => { const media = window.matchMedia('(max-width: 960px)'); const collapse = () => { if (media.matches) setLibraryOpen(false) }; media.addEventListener('change', collapse); return () => media.removeEventListener('change', collapse) }, [])
  useEffect(() => { writeSetting('bim.chatWidth', String(chatWidth)) }, [chatWidth])
  const refreshWorkspace = useCallback(async () => { if (!buildingId) return; const generation = ++workspaceEpoch.current; const result = await api.getWorkspace(buildingId); if (generation === workspaceEpoch.current && activeBuilding.current === buildingId) { const added = result.models.map(model => model.id).filter(id => !knownModelIds.current.has(id)); result.models.forEach(model => knownModelIds.current.add(model.id)); if (added.length && surface === 'workspace') setVisibleModelIds(previous => [...previous, ...added]); setWorkspace(result) } }, [buildingId, surface])
  const outboxSent = useCallback(() => {
    // Do not supersede the initial request: it owns the loading indicator.
    if (!loading && workspace?.building.id === buildingId) void refreshWorkspace().catch(() => {})
  }, [loading, workspace?.building.id, buildingId, refreshWorkspace])
  const refreshPlanPages = useCallback(async (owner: string) => {
    if (activeBuilding.current !== owner || buildingId !== owner) return
    await refreshWorkspace()
  }, [buildingId, refreshWorkspace])
  const refreshBuildings = useCallback(async () => {
    setLoading(true); setError('')
    try { const result = await api.getBuildings(); setBuildings(result); setBuildingId(previous => result.some(item => item.id === previous) ? previous : result.find(item => item.id === readSetting('bim.buildingId', ''))?.id ?? result[0]?.id ?? ''); if (!result.length) setLoading(false) }
    catch (error) { setError((error as Error).message); setLoading(false) }
  }, [])
  useEffect(() => { void refreshBuildings(); void api.getCapabilities().then(setCapabilities).catch(() => {}) }, [refreshBuildings])
  useEffect(() => {
    if (!buildingId) return
    const controller = new AbortController(); const generation = ++workspaceEpoch.current
    setObjectReviewOpen(false); setObjectReviewRequest(null); setReviewOverlay(null); setReviewFocus(null); setSurface('workspace'); setLibrarySection('documents'); setUpload(null); setReviewOpen(false); setCompareDocument(null); setLoading(true); setError(''); setWorkspace(null); setTabs([modelTab]); setActiveTabId('model'); setSelectedIssueId(null); setEditor(null); setPickedLocation(null); setPickedCapture(null); setRestoreLocation(null); setSelectedObject(null); setEvidenceSource(null); setVisualSource(null); setSourceModel(null); setActuallyLoadedModelVersionIds([]); setLevelId(''); setDiscipline(''); dirty.current.clear(); writeSetting('bim.buildingId', buildingId)
    api.getWorkspace(buildingId, controller.signal).then(result => { if (generation !== workspaceEpoch.current) return; setWorkspace(result); knownModelIds.current = new Set(result.models.map(model => model.id)); const architecture = result.models.filter(model => model.discipline === 'A'); setVisibleModelIds((architecture.length ? architecture : result.models.slice(0, 1)).map(model => model.id)) }).catch(error => { if (error.name !== 'AbortError' && generation === workspaceEpoch.current) setError(error.message) }).finally(() => { if (generation === workspaceEpoch.current) setLoading(false) })
    return () => controller.abort()
  }, [buildingId])
  useEffect(() => { if (!workspace?.jobs.some(job => ['queued', 'running', 'pending'].includes(job.status))) return; const interval = window.setInterval(() => { void refreshWorkspace().catch(() => {}) }, 2500); return () => window.clearInterval(interval) }, [workspace?.jobs, refreshWorkspace])
  const guard = (action: () => void, keys?: string[]) => { const relevant = (keys ?? [...dirty.current.keys()]).filter(key => dirty.current.get(key)?.dirty); if (!relevant.length) action(); else { setGuardError(''); setPendingAction({ action, keys: relevant }) } }
  const saveAndProceed = async () => {
    if (!pendingAction) return; setGuardBusy(true); setGuardError('')
    try {
      for (const key of pendingAction.keys) { const item = dirty.current.get(key); if (item?.dirty && (!item.save || !(await item.save()))) { setGuardError('Alla ändringar är inte sparade. Kontrollera felet i arbetsytan eller spara igen.'); return } }
      if (pendingAction.keys.some(key => dirty.current.get(key)?.dirty)) { setGuardError('Nya ändringar gjordes under sparningen. Spara igen eller avbryt.'); return }
      const action = pendingAction.action; setPendingAction(null); action()
    } catch (error) { setGuardError((error as Error).message) } finally { setGuardBusy(false) }
  }
  const openDocument = useCallback((document: WorkspaceDocument, versionId?: string, page = 1, highlight?: string, point?: [number, number]) => {
    const version = versionId ? document.versions.find(version => version.id === versionId) : document.versions.find(version => version.id === document.currentVersionId); if (!version || version.status !== 'ready') { setError('Den valda revisionen är inte tillgänglig. Uppdatera underlaget och försök igen.'); return }
    if (!Number.isInteger(page) || page < 1 || page > version.pageCount) { setError('Den valda sidan finns inte i revisionen. Uppdatera underlaget och försök igen.'); return }
    const tab: WorkspaceTab = { id: `document:${version.id}`, kind: 'document', title: document.title, documentId: document.id, versionId: version.id, page, requestId: requestId(), highlight, point }
    const open = () => { setSurface('workspace'); setTabs(previous => previous.some(item => item.id === tab.id) ? previous.map(item => item.id === tab.id ? tab : item) : [...previous, tab]); setActiveTabId(tab.id) }
    const existing = tabsRef.current.find(item => item.id === tab.id)
    // A different tab stays mounted; changing a page within one tab replaces its draft surface.
    if (existing?.kind === 'document' && existing.page !== page) guard(open, [tab.id])
    else open()
  }, [])
  const openPublishedModel = (model: Model, versionId: string, generationId?: string) => {
    const version = model.versions.find(item => item.id === versionId && item.status === 'ready')
    if (!version || !generationId || version.indexGenerationId !== generationId) { setError('Modellrevisionens generation är inte tillgänglig. Uppdatera arbetsytan.'); return }
    guard(() => {
      setObjectReviewOpen(false); setObjectReviewRequest(null); setReviewOverlay(null); setReviewFocus(null); setSourceModel(null); setEvidenceSource(null); setSelectedObject(null); setPickedLocation(null); setPickedCapture(null); setSelectedIssueId(null); setEditor(null)
      setVisibleModelIds([model.id]); setDiscipline(''); setLevelId('')
      setRestoreLocation({ kind: 'model', modelVersionId: versionId, indexGenerationId: generationId, visibleModelVersionIds: [versionId], filters: {} })
      setActiveTabId('model'); setSurface('workspace')
    }, ['issue-editor'])
  }
  const openSource = useCallback((source: ChatSource) => {
    setObjectReviewOpen(false); setObjectReviewRequest(null); setReviewOverlay(null); setReviewFocus(null);
    if (isVisualSource(source)) { setVisualSource(source); return }
    if (isEntitySource(source)) { setEvidenceSource(source); return }
    if (isModelSource(source)) {
      const knownModel = workspace?.models.find(model => model.id === source.documentId && model.versions.some(version => version.id === source.versionId))
      setPickedLocation(null); setPickedCapture(null); setSelectedObject(null)
      if (!source.indexGenerationId || source.renderable === false || !source.point && !source.objectId) { setEvidenceSource(source); return }
      setEvidenceSource(null)
      const model = knownModel ?? { id: source.documentId, title: source.title ?? source.filename ?? 'Sparad modellkälla', discipline: '', currentVersionId: source.versionId,
        versions: [{ id: source.versionId, modelId: source.documentId, revision: source.revision ?? 'Sparad revision', filename: source.filename ?? 'Modelloriginal', status: 'ready', indexGenerationId: source.indexGenerationId }] }
      setSourceModel(knownModel ? null : model)
      setVisibleModelIds([model.id]); setDiscipline(''); setLevelId(''); setSelectedIssueId(null)
      setRestoreLocation({ kind: 'model', modelVersionId: source.versionId, objectId: source.objectId, point: source.point, indexGenerationId: source.indexGenerationId, visibleModelVersionIds: [source.versionId], filters: {} })
      setActiveTabId('model'); setSurface('workspace')
      return
    }
    if (!('page' in source)) return
    const document = workspace?.documents.find(document => document.id === source.documentId)
    const owner = document ?? { id: source.documentId, title: source.title ?? source.filename ?? 'Sparad dokumentkälla', kind: 'document' as const, discipline: '', versions: [{ id: source.versionId, documentId: source.documentId, revision: source.revision ?? 'Sparad revision', filename: source.filename ?? 'Dokumentoriginal', pageCount: source.page, status: 'ready' as const, indexStatus: 'ready', createdAt: '' }] }
    setEvidenceSource(null); openDocument(owner, source.versionId, source.page, source.excerpt)
  }, [workspace?.documents, workspace?.models, openDocument])
  const restoreIssue = (issue: Issue) => {
    setObjectReviewOpen(false); setObjectReviewRequest(null); setReviewOverlay(null); setReviewFocus(null);
    setPickedLocation(null); setPickedCapture(null); setSourceModel(null); setSelectedObject(null); setRestoreLocation(null)
    const target = issueLocation(issue)
    if (target?.kind === 'drawing') { const location = target; const document = workspace?.documents.find(document => document.versions.some(version => version.id === location.versionId)); if (document) openDocument(document, location.versionId, location.page, undefined, location.point); else setError('Den sparade ritningsrevisionen är inte tillgänglig. Ingen aktuell revision ersätter den.') }
    else if (target?.kind === 'model') { const location = structuredClone(target); const requiredIds = [location.modelVersionId, ...(location.visibleModelVersionIds ?? [])]; const matchingModels = workspace?.models.filter(model => model.versions.some(version => requiredIds.includes(version.id))) ?? []; setVisibleModelIds(matchingModels.map(model => model.id)); setDiscipline(''); setLevelId(''); setRestoreLocation(location); setActiveTabId('model') }
  }
  const chooseIssue = (issue: Issue) => guard(() => { setEditor(null); setSelectedIssueId(issue.id); restoreIssue(issue); setSurface('workspace') }, ['issue-editor'])
  const recoverOutbox = (item: OutboxItem) => guard(() => {
    const open = (draft: IssueDraft) => { if (activeBuilding.current !== item.buildingId) return; setSelectedIssueId(null); setEditor({ key: requestId(), draft, files: item.files.map(row => row.file), outboxItem: item }); setSurface('workspace') }
    if (item.issue) void api.getIssue(item.issue.id).then(issue => open(snapshotDraft(issue))).catch(cause => setError(cause.message))
    else open({ ...structuredClone(item.draft), createRequestId: requestId() })
  }, ['issue-editor'])
  const openOutboxIssue = (issue: Issue) => {
    void api.getIssue(issue.id).then(current => {
      if (activeBuilding.current !== buildingId) return
      setWorkspace(previous => previous ? { ...previous, issues: [...previous.issues.filter(item => item.id !== current.id), current] } : previous)
      chooseIssue(current)
    }).catch(cause => setError(cause.message))
  }
  const pickLocation = (location: IssueLocation, capture?: File) => { setPickedLocation(structuredClone(location)); setPickedCapture(capture ?? null); setPickEpoch(value => value + 1) }
  const selectObject = useCallback((object: ObjectSelection | null) => { setSelectedObject(object); setPickedLocation(null); setPickedCapture(null) }, [])
  const newIssue = () => guard(() => {
    const current = tabs.find(tab => tab.id === activeTabId)
    const pickedMatches = pickedLocation && (current?.kind === 'model' && pickedLocation.kind === 'model' || current?.kind === 'document' && pickedLocation.kind === 'drawing' && current.versionId === pickedLocation.versionId && current.page === pickedLocation.page)
    const sources: Source[] = current?.kind === 'document' ? [{ documentId: current.documentId, versionId: current.versionId, page: current.page }] : []
    if (pickedMatches && pickedLocation.kind === 'model' && pickedLocation.indexGenerationId) {
      const model = workspace?.models.find(item => item.versions.some(version => version.id === pickedLocation.modelVersionId))
      if (model) sources.push({ kind: 'model', documentId: model.id, versionId: pickedLocation.modelVersionId, indexGenerationId: pickedLocation.indexGenerationId, objectId: pickedLocation.objectId, point: pickedLocation.point, title: model.title })
    }
    setSelectedIssueId(null); setEditor({ key: requestId(), files: pickedMatches && pickedCapture ? [pickedCapture] : [], draft: { title: '', description: '', status: 'open', location: pickedMatches ? structuredClone(pickedLocation) : null, sources, createRequestId: requestId() } })
  }, ['issue-editor'])
  const closeTab = (id: string) => guard(() => { setTabs(previous => { const next = previous.filter(tab => tab.id !== id); if (activeTabId === id) setActiveTabId(next.at(-1)?.id ?? 'model'); return next }); dirty.current.delete(id) }, [id])
  const startResize = (event: React.PointerEvent<HTMLDivElement>) => {
    event.preventDefault(); event.currentTarget.setPointerCapture(event.pointerId)
    const move = (moveEvent: PointerEvent) => { const rect = shell.current?.getBoundingClientRect(); if (rect) setChatWidth(Math.max(300, Math.min(rect.width * .5, rect.right - moveEvent.clientX))) }
    const stop = () => { window.removeEventListener('pointermove', move); window.removeEventListener('pointerup', stop); window.removeEventListener('pointercancel', stop); document.body.classList.remove('resizing-panels') }
    window.addEventListener('pointermove', move); window.addEventListener('pointerup', stop); window.addEventListener('pointercancel', stop); document.body.classList.add('resizing-panels')
  }
  const openObjectReview = (request: ReviewRequest) => {
    setObjectReviewRequest(request); setObjectReviewOpen(true); setSurface('workspace'); setActiveTabId('model')
  }
  const showReviewOverlay = useCallback((overlay: ReviewOverlay | null) => {
    setReviewOverlay(overlay); setReviewFocus(null)
    if (overlay) { setPickedLocation(null); setPickedCapture(null); setSelectedObject(null); setRestoreLocation(null); setSourceModel(null); setSurface('workspace'); setActiveTabId('model') }
  }, [])
  const activeTab = tabs.find(tab => tab.id === activeTabId) ?? tabs[0]
  const activeDocument = activeTab?.kind === 'document' ? workspace?.documents.find(document => document.id === activeTab.documentId) : undefined
  const selectedIssue = workspace?.issues.find(issue => issue.id === selectedIssueId) ?? null
  const displayedModels = sourceModel ? [sourceModel] : workspace?.models.filter(model => visibleModelIds.includes(model.id)) ?? []
  // Failed replacements keep the previous scene, so only committed viewport revisions form its context.
  const tabVersionIds = (tab: WorkspaceTab): string[] => tab.kind === 'model' ? actuallyLoadedModelVersionIds : tab.kind === 'document' ? [tab.versionId] : [tab.baseVersionId, tab.overlayVersionId]
  const activeVersionIds = activeTab ? tabVersionIds(activeTab) : []
  const openVersionIds = [...new Set(tabs.flatMap(tabVersionIds))]

  const visibleVersionCount = actuallyLoadedModelVersionIds.length
  return <div className="workspace-app">
    <header className="workspace-topbar"><div className="brand"><strong>byggblick</strong></div><div className="project-picker"><Building2 size={14} /><select value={buildingId} aria-label="Byggnad" onChange={event => { const id = event.target.value; if (id === '__new') setNewBuildingOpen(true); else guard(() => setBuildingId(id)) }}>{!buildings.length && <option value="">Välj byggnad</option>}{buildings.map(building => <option key={building.id} value={building.id}>{building.name}</option>)}<option value="__new">+ Ny byggnad</option></select><ChevronDown size={12} /></div><nav className="building-surface-nav" aria-label="Byggnadsvyer"><button id="building-overview-toggle" className="button small" disabled={!workspace} aria-pressed={surface === 'overview'} onClick={() => setSurface('overview')}>Byggnadsöversikt</button><span className="building-surface-divider" aria-hidden="true" /><button className="button small" disabled={!workspace} aria-pressed={surface === 'workspace'} onClick={() => setSurface('workspace')}>Arbetsyta</button></nav><div className="topbar-actions"><button className="icon-button" title="Uppdatera arbetsyta" aria-label="Uppdatera arbetsyta" onClick={() => void (buildingId ? refreshWorkspace() : refreshBuildings()).catch(error => setError(error.message))}><RefreshCw size={14} /></button><span className="avatar" title="Projektarbetsyta">B</span></div></header>
    {error && <div className="global-error" role="alert"><span>{error}</span><button className="text-button" onClick={() => void (buildingId ? refreshWorkspace().then(() => setError('')) : refreshBuildings()).catch(error => setError(error.message))}>Försök igen</button><button className="icon-button" aria-label="Stäng fel" onClick={() => setError('')}><X size={13} /></button></div>}
    <IssueOutbox buildingId={buildingId} onSent={outboxSent} onOpen={openOutboxIssue} onRecover={recoverOutbox} />
    {loading ? <main className="workspace-loading"><LoaderCircle size={24} className="spin" /><p>Laddar arbetsytan…</p></main> : !workspace ? <main className="workspace-loading"><Building2 size={30} strokeWidth={1.3} /><h1>{error ? 'Arbetsytan kunde inte öppnas' : 'En plats för byggnadens underlag.'}</h1><p>{error ? 'Kontrollera att API-servern körs och försök igen.' : 'Skapa en byggnad och samla modeller, ritningar och rapporter.'}</p><button className="button primary" onClick={() => setNewBuildingOpen(true)}><Plus size={14} />Skapa byggnad</button></main> : <div className="workspace-shell" ref={shell} style={{ '--chat-width': `${chatWidth}px` } as React.CSSProperties}>
      <BuildingOverview key={`overview:${workspace.building.id}`} active={surface === 'overview'} workspace={workspace} onDirtyChange={dirtyCallback('plan-page-editor')} onPlanPagesChanged={refreshPlanPages} onBack={() => setSurface('workspace')} onDocument={openDocument} onModel={openPublishedModel} onUpload={(kind, initialLevelId) => setUpload({ model: kind === 'model', initialKind: kind === 'model' ? undefined : kind, initialLevelId })} onJobs={() => { setSurface('workspace'); setLibraryOpen(true); setLibrarySection('jobs'); setLibraryRequest(value => value + 1) }} />
      <div className="workspace-workarea" hidden={surface === 'overview'}>
      {libraryOpen && <LibraryPanel key={`${workspace.building.id}:${libraryRequest}`} initialTab={librarySection} onOpenModelVersion={(id, versionId, generationId) => { const model = workspace.models.find(item => item.id === id); if (model) openPublishedModel(model, versionId, generationId) }} workspace={workspace} activeVersionId={activeTab?.kind === 'document' ? activeTab.versionId : undefined} selectedIssueId={selectedIssueId} visibleModelIds={visibleModelIds} onToggleModel={id => { setObjectReviewOpen(false); setObjectReviewRequest(null); setReviewOverlay(null); setReviewFocus(null); setSourceModel(null); setRestoreLocation(null); setVisibleModelIds(previous => previous.includes(id) ? previous.filter(value => value !== id) : [...previous, id]) }} onOpenModel={() => { if (sourceModel) { setSourceModel(null); setRestoreLocation(null); const architecture = workspace.models.filter(model => model.discipline === 'A'); setVisibleModelIds((architecture.length ? architecture : workspace.models.slice(0, 1)).map(model => model.id)) } setActiveTabId('model') }} onDocument={openDocument} onIssue={chooseIssue} onUpload={(document, model, initialKind, initialLevelId) => setUpload({ document, model, initialKind, initialLevelId })} onClose={() => setLibraryOpen(false)} levelId={levelId} discipline={discipline} onLevel={setLevelId} onDiscipline={setDiscipline} onProcessJobs={async () => { setProcessing(true); try { await api.processJobs(); await refreshWorkspace() } catch (error) { setError((error as Error).message) } finally { setProcessing(false) } }} processing={processing} onReview={() => setReviewOpen(true)} devEndpoints={capabilities?.devEndpoints ?? false} onJobAction={async (id, action) => { try { await (action === 'retry' ? api.retryJob(id) : api.cancelJob(id)); await refreshWorkspace() } catch (error) { setError((error as Error).message) } }} />}
      <main className="workspace-main"><div className="workspace-tabbar"><button className={`icon-button navigator-toggle ${libraryOpen ? 'selected' : ''}`} title="Show project content" aria-label="Show project content" aria-pressed={libraryOpen} onClick={() => setLibraryOpen(!libraryOpen)}><PanelLeft size={15} /></button><div className="workspace-tabs" role="tablist" aria-label="Öppna vyer" onKeyDown={event => { if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return; const current = tabs.findIndex(tab => tab.id === activeTabId); const next = event.key === 'Home' ? 0 : event.key === 'End' ? tabs.length - 1 : (current + (event.key === 'ArrowRight' ? 1 : -1) + tabs.length) % tabs.length; event.preventDefault(); setActiveTabId(tabs[next].id); document.getElementById(`tab-${tabs[next].id}`)?.focus() }}>{tabs.map(tab => <div className={`workspace-tab ${activeTabId === tab.id ? 'active' : ''}`} key={tab.id}><button role="tab" tabIndex={activeTabId === tab.id ? 0 : -1} aria-selected={activeTabId === tab.id} aria-controls={`pane-${tab.id}`} id={`tab-${tab.id}`} onClick={() => setActiveTabId(tab.id)}>{tab.kind === 'model' ? <Box size={13} /> : tab.kind === 'compare' ? <Columns2 size={13} /> : <FileText size={13} className="pdf-icon" />}<span>{tab.title}</span>{dirty.current.get(tab.id)?.dirty && <i className="dirty-dot" />}</button>{tab.kind !== 'model' && <button className="tab-close" aria-label={`Stäng ${tab.title}`} onClick={() => closeTab(tab.id)}><X size={11} /></button>}</div>)}</div><button className="icon-button tab-add" title="Öppna underlag" aria-label="Öppna underlag" onClick={() => setLibraryOpen(true)}><Plus size={14} /></button><div className="workspace-file-actions"><button className="text-button" onClick={() => { setObjectReviewOpen(true); setSurface('workspace') }}>Sparade granskningar</button><button className="icon-button" title="Granska underlag" aria-label="Granska underlag" onClick={() => setReviewOpen(true)}><SearchCheck size={14} /></button><button className="icon-button" title="Ladda upp" aria-label="Ladda upp" onClick={() => setUpload({})}><Upload size={14} /></button></div></div>
        <div className={`workspace-canvas ${editor ? 'placing-issue' : ''}`}>
          <div className="workspace-contextbar" aria-label="Aktuell vy">
            <div className="context-card-heading"><span className="context-card-icon">{activeTab.kind === 'model' ? <Box size={12} /> : activeTab.kind === 'compare' ? <Columns2 size={12} /> : <FileText size={12} />}</span><span>{workspace.building.name}</span></div>
            {hasDirty && <div className="workspace-unsaved-state"><span className="dirty-dot" />Osparade ändringar</div>}
            <h1 title={activeTab.title}>{activeTab.title}</h1>
            <p>{activeTab.kind === 'model' ? `${visibleVersionCount} ${visibleVersionCount === 1 ? 'modell' : 'modeller'} synliga · ${workspace.issues.length} problem` : activeTab.kind === 'document' ? `Sida ${activeTab.page} · ${activeDocument?.kind === 'drawing' ? 'Ritning' : 'Underlag'}` : 'Två dokumentrevisioner'}</p>
            <div className="workspace-context-actions">{activeDocument && activeTab.kind === 'document' && <><select className="revision-select" aria-label="Aktiv dokumentrevision" value={activeTab.versionId} onChange={event => openDocument(activeDocument, event.target.value)}>{activeDocument.versions.map(version => <option key={version.id} value={version.id}>Rev. {version.revision}</option>)}</select><button className="text-button" disabled={activeDocument.versions.length < 2} onClick={() => setCompareDocument(activeDocument)} title={activeDocument.versions.length < 2 ? 'Ladda upp minst två revisioner för att jämföra' : 'Jämför revisioner'}><Columns2 size={12} />Jämför</button></>}</div>
          </div>
          <div className="workspace-canvas-actions">{sourceModel && activeTab.kind === 'model' && <span role="status">Sparad modellkälla · skrivskyddad</span>}<button className="button small new-issue-button" disabled={!!sourceModel && activeTab.kind === 'model'} onClick={newIssue}><MapPin size={12} />Nytt problem</button></div>
          {tabs.map(tab => <section role="tabpanel" id={`pane-${tab.id}`} aria-labelledby={`tab-${tab.id}`} key={tab.id} className="viewport-pane" style={{ display: activeTabId === tab.id ? 'flex' : 'none' }}><LazyViewport key={workspace.building.id} load={loadWorkspaceTabHost} viewProps={{ active: surface === 'workspace' && tab.id === activeTabId, tab, documents: workspace.documents, models: displayedModels, totalModelCount: workspace.models.length, issues: workspace.issues, selectedIssueId, visibleModelIds, levelId: '', restoreLocation, reviewOverlay, reviewFocus, onLoadedVersionsChange: modelVersionsLoaded, onObjectSelected: selectObject, onClearLevelFilter: () => {}, onPageChange: page => setTabs(previous => previous.map(item => item.id === tab.id && item.kind === 'document' ? { ...item, page } : item)), onPickLocation: (location, capture) => { if (tab.kind !== 'model' || !sourceModel) pickLocation(location, capture) }, onSelectIssue: id => { const issue = workspace.issues.find(item => item.id === id); if (issue) chooseIssue(issue) }, onDirtyChange: dirtyCallback(tab.id) }} beforeRetry={retry => { const pending = dirty.current.get(tab.id); if (pending?.dirty && pending.save) { const save = pending.save; pending.save = async () => { const saved = await save(); if (saved) { dirty.current.set(tab.id, { dirty: false }); setDirtyEpoch(value => value + 1) } return saved } } guard(retry, [tab.id]) }} /></section>)}
          {activeTab.kind === 'model' && workspace.models.length === 0 && <div className="model-upload-overlay"><div className="empty-workspace-icon"><Box size={27} strokeWidth={1.1} /></div><span className="eyebrow">Byggnadens arbetsyta</span><h1>Samla bilden av byggnaden.</h1><p>Öppna en ritning, lägg till en BIM-modell eller koppla en besiktningsrapport.</p><div><button className="button primary" onClick={() => setUpload({})}><Upload size={14} />Ladda upp underlag</button><button className="button" onClick={() => setUpload({ model: true })}><Box size={14} />Lägg till modell</button></div>{capabilities?.devEndpoints && <button className="demo-button" disabled={seedBusy} onClick={async () => { setSeedBusy(true); try { await api.seedDemo(buildingId); const fresh = await api.getWorkspace(buildingId); setWorkspace(fresh); setVisibleModelIds(fresh.models.map(model => model.id)); setLibraryOpen(true) } catch (error) { setError((error as Error).message) } finally { setSeedBusy(false) } }}>{seedBusy ? 'Skapar demonstration…' : 'Prova med syntetiskt demo-underlag'}<ChevronRight size={12} /></button>}</div>}
          {editor ? <IssueEditor key={editor.key} buildingId={buildingId} initial={editor.draft} initialFiles={editor.files} outboxItem={editor.outboxItem} documents={workspace.documents} models={workspace.models} onSource={openSource} onClose={() => guard(() => setEditor(null), ['issue-editor'])} pickedLocation={pickedLocation} pickedCapture={pickedCapture} pickEpoch={pickEpoch} onDirtyChange={editorDirty} onQueued={() => setEditor(null)} onPersisted={async issue => { setWorkspace(previous => previous ? { ...previous, issues: previous.issues.some(item => item.id === issue.id) ? previous.issues.map(item => item.id === issue.id ? issue : item) : [...previous.issues, issue] } : previous) }} onDone={issue => { setEditor(null); setSelectedIssueId(issue.id) }} /> : selectedIssue && <IssueInspector onRefresh={refreshWorkspace} issue={selectedIssue} documents={workspace.documents} models={workspace.models} onSource={openSource} onClose={() => setSelectedIssueId(null)} onEdit={() => setEditor({ key: requestId(), draft: snapshotDraft(selectedIssue) })} onRestore={() => restoreIssue(selectedIssue)} />}
          {editor && !pickedLocation && !editor.draft.location && <div className="placement-hint"><MapPin size={13} />Välj en plats i ritningen eller modellen</div>}
        </div>
        {objectReviewOpen && <ObjectReviewPanel key={buildingId} buildingId={buildingId} request={objectReviewRequest} onOverlay={showReviewOverlay} onFocus={row => { setReviewFocus(row); setActiveTabId('model') }} onClose={() => { setObjectReviewOpen(false); setObjectReviewRequest(null); setReviewOverlay(null); setReviewFocus(null) }} />}
      </main></div><div className="panel-resizer" role="separator" aria-label="Ändra chattens bredd" aria-orientation="vertical" aria-valuenow={Math.round(chatWidth)} tabIndex={0} onPointerDown={startResize} onKeyDown={event => { if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') { event.preventDefault(); setChatWidth(previous => Math.max(300, Math.min(600, previous + (event.key === 'ArrowLeft' ? 20 : -20)))) } }} /><ChatPanel onReview={openObjectReview} key={buildingId} buildingId={buildingId} conversations={workspace.conversations} documents={workspace.documents} models={workspace.models} selectedIssue={selectedIssue} selectedObject={activeTab?.kind === 'model' && !sourceModel ? selectedObject : null} activeVersionIds={activeVersionIds} openVersionIds={openVersionIds} onSource={openSource} onRefresh={refreshWorkspace} />
    </div>}
    {visualSource && <VisualEvidenceDialog source={visualSource} onClose={() => setVisualSource(null)} />}
    {evidenceSource && <EvidenceDialog key={`${isEntitySource(evidenceSource) ? evidenceSource.entityId + evidenceSource.entityRevision : evidenceSource.versionId}`} buildingId={buildingId} source={evidenceSource} onClose={() => setEvidenceSource(null)} onSource={openSource} onCurrent={id => { const issue = workspace?.issues.find(item => item.id === id); if (issue) { setEvidenceSource(null); chooseIssue(issue) } else setError('Anteckningen finns inte längre i aktuellt innehåll. Den sparade revisionen finns kvar.') }} />}
    {upload && workspace && <UploadDialog key={workspace.building.id} workspace={workspace} {...upload} onClose={() => { if (uploadRef.current === upload && activeBuilding.current === workspace.building.id) setUpload(null) }} onDone={async (documentId, versionId) => { const owner = workspace.building.id; if (uploadRef.current !== upload || activeBuilding.current !== owner) return; await refreshWorkspace(); if (uploadRef.current !== upload || activeBuilding.current !== owner) return; if (documentId && versionId) { const fresh = await api.getWorkspace(owner); if (uploadRef.current !== upload || activeBuilding.current !== owner) return; const document = fresh.documents.find(document => document.id === documentId); if (document?.versions.some(version => version.id === versionId && version.status === 'ready')) openDocument(document, versionId); else setSurface('overview') } }} />}
    {reviewOpen && workspace && <ReviewDialog workspace={workspace} onClose={() => setReviewOpen(false)} onRefresh={refreshWorkspace} onSource={openSource} pickedLocation={pickedLocation} capabilities={capabilities} onAccepted={issue => { if (activeBuilding.current !== workspace.building.id) return; setReviewOpen(false); chooseIssue(issue) }} />}
    {compareDocument && <CompareChooser document={compareDocument} onClose={() => setCompareDocument(null)} onCompare={(baseVersionId, overlayVersionId) => { const tab: WorkspaceTab = { id: `compare:${baseVersionId}:${overlayVersionId}`, kind: 'compare', documentId: compareDocument.id, title: compareDocument.title, baseVersionId, overlayVersionId }; setTabs(previous => previous.some(item => item.id === tab.id) ? previous : [...previous, tab]); setActiveTabId(tab.id); setCompareDocument(null) }} />}
    {newBuildingOpen && <Dialog title="Ny byggnad" onClose={() => setNewBuildingOpen(false)}><form onSubmit={async event => { event.preventDefault(); if (!newBuildingName.trim()) return; try { const building = await api.createBuilding(newBuildingName.trim()); setBuildings(previous => [...previous, building]); guard(() => setBuildingId(building.id)); setNewBuildingName(''); setNewBuildingOpen(false) } catch (error) { setError((error as Error).message) } }}><div className="dialog-content"><label className="field-label">Byggnadens namn<input autoFocus value={newBuildingName} onChange={event => setNewBuildingName(event.target.value)} placeholder="Ange byggnad" /></label></div><footer className="dialog-footer"><button type="button" className="button" onClick={() => setNewBuildingOpen(false)}>Avbryt</button><button className="button primary" disabled={!newBuildingName.trim()}>Skapa byggnad</button></footer></form></Dialog>}
    {pendingAction && <Dialog title="Osparade ändringar" onClose={() => { if (!guardBusy) setPendingAction(null) }}><div className="dialog-content"><p>Arbetsytan innehåller ändringar som inte är sparade. Spara dem innan du fortsätter, eller kassera dem.</p>{guardError && <div className="inline-error" role="alert">{guardError}</div>}</div><footer className="dialog-footer"><button className="button" disabled={guardBusy} onClick={() => setPendingAction(null)}>Avbryt</button><button className="button danger-quiet" disabled={guardBusy} onClick={() => { const action = pendingAction.action; pendingAction.keys.forEach(key => dirty.current.delete(key)); setPendingAction(null); action() }}>Kassera</button><button className="button primary" disabled={guardBusy} onClick={saveAndProceed}>{guardBusy ? 'Sparar…' : 'Spara och fortsätt'}</button></footer></Dialog>}
  </div>
}

function CompareChooser({ document, onClose, onCompare }: { document: WorkspaceDocument; onClose: () => void; onCompare: (baseId: string, overlayId: string) => void }) {
  const [baseId, setBaseId] = useState(document.versions.at(-2)?.id ?? ''); const [overlayId, setOverlayId] = useState(currentVersion(document)?.id ?? '')
  return <Dialog title="Jämför dokumentrevisioner" onClose={onClose}><div className="dialog-content"><p className="dialog-intro">{document.title}</p><div className="form-grid"><label className="field-label">Basrevision<select value={baseId} onChange={event => setBaseId(event.target.value)}>{document.versions.map(version => <option key={version.id} value={version.id}>{version.revision} · {version.filename}</option>)}</select></label><label className="field-label">Överlagring<select value={overlayId} onChange={event => setOverlayId(event.target.value)}>{document.versions.map(version => <option key={version.id} value={version.id}>{version.revision} · {version.filename}</option>)}</select></label></div></div><footer className="dialog-footer"><button className="button" onClick={onClose}>Avbryt</button><button className="button primary" disabled={!baseId || !overlayId || baseId === overlayId} onClick={() => onCompare(baseId, overlayId)}><Columns2 size={13} />Öppna jämförelse</button></footer></Dialog>
}
