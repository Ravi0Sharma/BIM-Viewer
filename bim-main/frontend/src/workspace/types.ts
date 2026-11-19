export type Building = { id: string; name: string; description?: string }
export type Level = { id: string; name: string; elevation?: number }
export type DocumentVersion = {
  id: string; documentId: string; revision: string; filename: string; pageCount: number
  indexGenerationId?: string | null; sequence?: number
  status: 'uploaded' | 'processing' | 'ready' | 'failed'; indexStatus: string; createdAt: string
}
export type WorkspaceDocument = {
  id: string; title: string; kind: 'drawing' | 'report' | 'document'; discipline: string
  levelId?: string | null; versions: DocumentVersion[]; currentVersionId?: string | null; planPages?: PlanPageLink[]
}
export type PlanPageLink = {
  id: string; buildingId: string; documentId: string; versionId: string; page: number
  levelIds: string[]; confirmed: boolean; entityRevision: number; confirmedAt: string | null; createdAt: string
}
export type Camera = { eye: number[]; look: number[]; up: number[] }
export type DrawingLocation = { kind: 'drawing'; versionId: string; page: number; point: [number, number] }
export type ModelLocation = {
  kind: 'model'; modelVersionId: string; objectId?: string; point: [number, number, number]
  indexGenerationId?: string
  camera?: Camera; visibleModelVersionIds?: string[]
  modelGenerations?: Record<string, string>
  filters?: { levelId?: string; hiddenObjectIds?: string[]; sectionPlanes?: { pos: number[]; dir: number[] }[]; projection?: string }
}
export type IssueLocation = DrawingLocation | ModelLocation
// Camera focus may resolve an object's bounds; manual anchors require a surface point; IFC findings use measured analysis points.
export type ModelViewTarget = Omit<ModelLocation, 'point'> & { point?: [number, number, number] }
export type DocumentSource = { textSource?: 'native' | 'ocr' | 'none'; documentId: string; versionId: string; page: number; excerpt?: string; chunkId?: string; index?: number; filename?: string; title?: string; revision?: string; indexGenerationId?: string }
export type ModelSource = {
  kind: 'model'; documentId: string; versionId: string; objectId?: string; point?: [number, number, number]; indexGenerationId?: string
  title?: string; excerpt?: string; index?: number; filename?: string; revision?: string
  renderable?: boolean
}
export type EntitySource = {
  kind: 'entityRevision'; buildingId: string; entityId: string; entityRevision: number; entityKind: 'issue' | 'annotation'
  excerpt: string; title?: string; index?: number; statusLabel?: string; locationLabel?: string; sourceVersionId?: string; sourceObjectId?: string
}
export type VisualCaptureInput = {
  kind: 'model' | 'drawing'; captureId: string; capturedAt: string; imageDataUrl: string
  models: { versionId: string; indexGenerationId: string }[]
  camera?: Camera & { projection: 'perspective' | 'orthographic'; fov?: number; scale?: number }
  filters: Record<string, unknown>; selectedObject?: ObjectRef
  drawing?: { versionId: string; indexGenerationId?: string; page: number; rotation: number; crop: [number, number, number, number] }
}
export type VisualContext = Omit<VisualCaptureInput, 'imageDataUrl'> & {
  id: string; image: { sha256: string; mimeType: string; width: number; height: number; byteSize: number; url: string }
}
export type VisualSource = { kind: 'visual'; visualContextId: string; title?: string; revision?: string; excerpt?: string; index?: number }
export type EvidenceSource = DocumentSource | ModelSource | EntitySource | VisualSource
export type Source = EvidenceSource
export type ChatSource = EvidenceSource
export type ObjectRef = { versionId: string; objectId: string; indexGenerationId?: string }
export type ObjectSelection = ObjectRef & { name?: string }
export type EntityRevision = {
  buildingId: string; entityId: string; entityRevision: number; entityKind?: 'issue' | 'annotation'; kind?: string
  snapshot: Partial<Issue> & { text?: string; type?: string }; operation?: string; recordedAt?: string
}
export const isModelSource = (source: EvidenceSource): source is ModelSource => 'kind' in source && source.kind === 'model'
export const isEntitySource = (source: EvidenceSource): source is EntitySource => 'kind' in source && source.kind === 'entityRevision'
export const isVisualSource = (source: EvidenceSource): source is VisualSource => 'kind' in source && source.kind === 'visual'
export function sourceLabel(source: EvidenceSource, documents: WorkspaceDocument[] = [], models: Model[] = []): string {
  if (isVisualSource(source)) return source.title ?? 'Fryst vybild'
  if (isEntitySource(source)) return `${source.title ?? 'Anteckning'} · sparad revision ${source.entityRevision}`
  const owner = isModelSource(source) ? models.find(item => item.id === source.documentId) : documents.find(item => item.id === source.documentId)
  const revision = owner?.versions.find(item => item.id === source.versionId)?.revision ?? source.revision ?? 'Revision'
  return `${owner?.title ?? source.title ?? source.filename ?? (isModelSource(source) ? 'Modell' : 'Dokument')} · ${revision}` + (isModelSource(source) ? source.objectId ? ` · ${source.objectId}` : ' · modell' : ` · s. ${source.page}${source.textSource === 'ocr' ? ' · OCR' : ''}`)
}
export type Attachment = { id: string; kind: 'file' | 'document' | 'uploadedBlob' | 'documentVersionReference'; filename?: string; versionId?: string; page?: number; url?: string; mediaType?: string }
export type Issue = {
  id: string; title: string; description: string; status: 'open' | 'in_progress' | 'resolved'
  location: IssueLocation | null; sources: Source[]; attachments: Attachment[]; entityRevision: number
  analysisLocation?: ModelLocation | null
  recheck?: IssueRecheck | null
  createdAt?: string
}
export type RecheckStatus = 'persists' | 'resolved' | 'reassess' | 'not_checked'
export type RecheckEvidence = {
  jobId: string; createdAt: string; jobStatus: string; status: RecheckStatus; label: string; reason: string
  baseline?: boolean; sources: ModelSource[]
  findings: { distanceMetres?: number; classification?: string }[]
  sourceSnapshots: { versionId: string; generationId: string }[]
}
export type IssueRecheck = {
  status: RecheckStatus; label: string; reason: string; canRecheck: boolean; history: RecheckEvidence[]
  currentVersions: { versionId: string; generationId: string }[]
}
export const issueLocation = (issue: Issue): IssueLocation | null => issue.location ?? issue.analysisLocation ?? null
export type ModelVersion = {
  id: string; modelId: string; revision: string; filename: string; status: string
  indexGenerationId?: string | null; indexStatus?: string; sequence?: number
  manifestUrl?: string | null; manifest?: Record<string, unknown>; createdAt?: string
}
export type Model = { id: string; name?: string; title: string; discipline: string; levelId?: string | null; versions: ModelVersion[]; currentVersionId?: string | null }
export type Conversation = { id: string; title: string; createdAt?: string; updatedAt?: string }
export type SearchScope = {
  focusRef?: ObjectRef | null
  structuredQuery?: import('./reviewTypes').ReviewQuery & { graph?: unknown }
  versionIds: string[]; generations?: unknown; objectRef?: ObjectRef | null; includeNotes?: boolean; noteScope?: string
  files?: { versionId: string; title: string; revision: string; kind: string }[]
}
export type SearchCoverage = {
  graphMode?: string; comparedIssueCount?: number
  retrievalEngine?: string; contextTokens?: number; contextBudgetTokens?: number; droppedByBudget?: number
  planner?: { status?: string; reason?: string; unresolved?: string[] }
  calculationFallback?: { scope?: SearchScope }
  queryKind?: string; issueCount?: number; returnedCount?: number; resultLimit?: number; truncated?: boolean; limitation?: string
  files?: { versionId: string; kind: string; status: string; limitation?: string; pagesWithoutText?: number[]; ocrPages?: number[]; ocrGaps?: { page: number; status: string; reason?: string }[] }[]
  noteCount?: number; noteContent?: string; attachmentContent?: string
}
export type Message = {
  id: string; role: 'user' | 'assistant'; content: string; status: string
  citations: ChatSource[]; createdAt?: string; requestId?: string; mode?: string
  searchScope?: SearchScope; searchCoverage?: SearchCoverage; incompleteReason?: string
  toolResults?: { kind?: string; coverage?: SearchCoverage }[]
  visualContext?: VisualContext | null
  issueContext?: { id?: string; title?: string; entityRevision?: number } | null
  retryInput?: { message: string; versionIds?: string[]; issueId?: string; visualContextId?: string; objectRef?: ObjectRef; focusRef?: ObjectRef; includeNotes?: boolean; noteScope?: 'auto' | 'linked' | 'project'; structuredQuery?: Record<string, unknown> }
}
export type Job = { id: string; type: string; status: string; step?: string; error?: string | null; result?: unknown; attempts?: number }
export type Proposal = {
  id: string; title: string; description: string; status: string; location: IssueLocation | null
  sources: Source[]; entityRevision: number; jobId?: string; issueId?: string
  proposalType?: 'issue' | 'model'; modelDefinition?: ModelDefinition; previewModelVersionId?: string
}
export type ModelDefinition = {
  versionId: string; page: number; width: number; height: number; metresPerPoint: number; heightMetres: number
  segments: { start: [number, number]; end: [number, number]; widthMetres: number }[]
  method?: string; observations?: string[] | string
}
export type Workspace = { building: Building; levels: Level[]; documents: WorkspaceDocument[]; models: Model[]; issues: Issue[]; conversations: Conversation[]; jobs: Job[] }
export type IssueDraft = { id?: string; title: string; description: string; status: Issue['status']; location: IssueLocation | null; sources: Source[]; entityRevision?: number; createRequestId: string }
export type WorkspaceTab =
  | { id: string; kind: 'model'; title: string }
  | { id: string; kind: 'document'; title: string; documentId: string; versionId: string; page: number; requestId: string; highlight?: string; point?: [number, number] }
  | { id: string; kind: 'compare'; title: string; documentId: string; baseVersionId: string; overlayVersionId: string }

export const issueStatusLabel: Record<Issue['status'], string> = { open: 'Öppet', in_progress: 'Pågår', resolved: 'Åtgärdat' }
export function currentVersion(document: WorkspaceDocument) {
  return document.versions.find(version => version.id === document.currentVersionId) ?? document.versions.at(-1)
}
export function modelVersion(model: Model) {
  return model.versions.find(version => version.id === model.currentVersionId) ?? model.versions.at(-1)
}
export function requestId() { return crypto.randomUUID() }
