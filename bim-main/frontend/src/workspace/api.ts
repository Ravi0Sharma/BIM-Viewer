import { isEntitySource, isModelSource, isVisualSource, type VisualContext, type Attachment, type Building, type ChatSource, type Conversation, type DocumentVersion, type EntityRevision, type Issue, type IssueDraft, type Job, type Message, type ObjectRef, type PlanPageLink, type Proposal, type SearchCoverage, type SearchScope, type Workspace, type WorkspaceDocument } from './types'

const ROOT = '/api/v1'
import type { ObjectReview, ReviewDetails, ReviewRequest } from './reviewTypes'
export class ApiError extends Error {
  constructor(message: string, public status: number) { super(message) }
}
async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  let response: Response
  try { response = await fetch(`${ROOT}${path}`, { credentials: 'include', ...init }) }
  catch (error) { if ((error as Error).name === 'AbortError') throw error; throw new ApiError('Kunde inte ansluta till servern. Kontrollera anslutningen och försök igen.', 0) }
  if (!response.ok) {
    const body = await response.json().catch(() => ({}))
    const detail = typeof body.detail === 'string' ? body.detail : typeof body.error === 'string' ? body.error : null
    throw new ApiError(response.status === 409 ? 'Någon har ändrat innehållet. Uppdatera och försök igen; ditt utkast finns kvar.' : detail ?? `Servern kunde inte genomföra begäran (${response.status}).`, response.status)
  }
  return response.status === 204 ? undefined as T : response.json()
}
function json(method: string, body: unknown): RequestInit { return { method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) } }
const reviewPath = (buildingId: string, id = '') => `/buildings/${encodeURIComponent(buildingId)}/object-reviews${id ? '/' + encodeURIComponent(id) : ''}`
export const prepareObjectReview = (buildingId: string, body: ReviewRequest, signal?: AbortSignal) => request<ObjectReview>(reviewPath(buildingId), { ...json('POST', body), signal })
export const getObjectReview = (buildingId: string, id: string, offset = 0, signal?: AbortSignal) => request<ObjectReview>(`${reviewPath(buildingId, id)}?offset=${offset}`, { signal })
export const listObjectReviews = (buildingId: string, signal?: AbortSignal) => request<{ id: string; title: string; createdAt: string }[]>(reviewPath(buildingId), { signal })
export const objectReviewMembers = (buildingId: string, id: string, signal?: AbortSignal) => request<ObjectRef[]>(`${reviewPath(buildingId, id)}/members`, { signal })
export const objectReviewDetails = (buildingId: string, id: string, index: number, signal?: AbortSignal) => request<ReviewDetails>(`${reviewPath(buildingId, id)}/objects/${index}`, { signal })
export const saveObjectReview = (buildingId: string, id: string, title: string, entityRevision: number, signal?: AbortSignal) => request<ObjectReview>(reviewPath(buildingId, id), { ...json('PATCH', { title, entityRevision }), signal })
export const getBuildings = (signal?: AbortSignal) => request<Building[]>('/buildings', { signal })
export const getWorkspace = (id: string, signal?: AbortSignal) => request<Workspace>(`/buildings/${id}/workspace`, { signal })
const planPagePath = (buildingId: string, documentId: string, versionId: string, page: number) => `/buildings/${buildingId}/documents/${documentId}/versions/${versionId}/plan-pages/${page}`
export const getPlanPage = (buildingId: string, documentId: string, versionId: string, page: number) => request<PlanPageLink | null>(planPagePath(buildingId, documentId, versionId, page))
export const savePlanPage = (buildingId: string, documentId: string, versionId: string, page: number, body: { levelIds: string[]; confirmed: true; entityRevision: number }) => request<PlanPageLink>(planPagePath(buildingId, documentId, versionId, page), json('PUT', body))
export const removePlanPage = (buildingId: string, documentId: string, versionId: string, page: number, entityRevision: number) => request<PlanPageLink>(`${planPagePath(buildingId, documentId, versionId, page)}?entityRevision=${entityRevision}`, { method: 'DELETE' })
export const createBuilding = (name: string) => request<Building>('/buildings', json('POST', { name }))
export const seedDemo = (id: string) => request<unknown>(`/buildings/${id}/demo-seed`, json('POST', {}))
export const processJobs = () => request<unknown>('/jobs/process-pending', json('POST', {}))
export const retryJob = (id: string) => request<Job>(`/jobs/${id}/retry`, json('POST', {}))
export const cancelJob = (id: string) => request<Job>(`/jobs/${id}/cancel`, json('POST', {}))
export const getJobs = (id: string) => request<Job[]>(`/buildings/${id}/jobs`)
export const getJob = (id: string, signal?: AbortSignal) => request<Job>(`/jobs/${id}`, { signal })
export const documentFileUrl = (id: string) => `${ROOT}/document-versions/${id}/file`
export const modelManifestUrl = (id: string, generationId?: string) => `${ROOT}/model-versions/${id}/manifest${generationId ? `?generationId=${encodeURIComponent(generationId)}` : ''}`
export const modelArtifactUrl = (id: string, generationId?: string) => `${ROOT}/model-versions/${id}/artifact${generationId ? `?generationId=${encodeURIComponent(generationId)}` : ''}`
export const modelFileUrl = (id: string) => `${ROOT}/model-versions/${id}/file`
export const attachmentFileUrl = (id: string) => `${ROOT}/attachments/${id}/file`
export async function uploadDocument(buildingId: string, file: File, fields: { title: string; kind: string; discipline: string; levelId: string; revision: string; documentId?: string }) {
  const form = new FormData(); form.append('file', file)
  for (const [key, value] of Object.entries(fields)) if (value && key !== 'documentId') form.append(key, value)
  return request<{ document: WorkspaceDocument; version: DocumentVersion; versionId: string; jobId: string }>(fields.documentId ? `/documents/${fields.documentId}/versions` : `/buildings/${buildingId}/documents`, { method: 'POST', body: form })
}
export async function uploadModel(buildingId: string, file: File, fields: { title: string; discipline: string; revision: string }) {
  const form = new FormData(); form.append('file', file); form.append('name', fields.title)
  for (const [key, value] of Object.entries(fields)) if (value) form.append(key, value)
  return request<{ jobId: string }>(`/buildings/${buildingId}/models`, { method: 'POST', body: form })
}
export const saveIssue = (buildingId: string, draft: IssueDraft, signal?: AbortSignal) => {
  const { id, createRequestId, entityRevision, ...fields } = draft
  const sources = fields.sources.map(source => {
    if (isModelSource(source)) { const { kind, documentId, versionId, objectId, point, excerpt, indexGenerationId, renderable } = source; return { kind, documentId, versionId, objectId, point, excerpt, indexGenerationId, renderable } }
    if (isVisualSource(source)) return { kind: source.kind, visualContextId: source.visualContextId }
    if (isEntitySource(source)) { const { kind, buildingId, entityId, entityRevision, entityKind, excerpt } = source; return { kind, buildingId, entityId, entityRevision, entityKind, excerpt } }
    const { documentId, versionId, page, excerpt, chunkId, indexGenerationId, textSource } = source; return { documentId, versionId, page, excerpt, chunkId, indexGenerationId, textSource }
  })
  return request<Issue>(id ? `/issues/${id}` : `/buildings/${buildingId}/issues`, { ...json(id ? 'PATCH' : 'POST', id ? { ...fields, sources, entityRevision } : { ...fields, sources, createRequestId }), signal })
}
export const getIssue = (id: string, signal?: AbortSignal) => request<Issue>(`/issues/${id}`, { signal })
export const recheckIssue = (id: string) => request<Job>(`/issues/${id}/rechecks`, json('POST', {}))
export const getEntityRevision = (buildingId: string, entityId: string, revision: number, signal?: AbortSignal) => request<EntityRevision>(`/buildings/${buildingId}/entities/${entityId}/revisions/${revision}`, { signal })
export type SearchResult = {
  scope: SearchScope; results: ChatSource[]; coverage?: SearchCoverage
  calculationAnswer?: string
}
export const search = (buildingId: string, body: { question: string; versionIds?: string[]; objectRef?: ObjectRef; includeNotes: boolean; noteScope: 'auto' | 'linked' | 'project'; limit?: number }, signal?: AbortSignal) => request<SearchResult>(`/buildings/${buildingId}/search`, { ...json('POST', body), signal })
export async function uploadAttachment(issueId: string, file: File, requestId?: string, signal?: AbortSignal) {
  const form = new FormData(); form.append('file', file); if (requestId) form.append('requestId', requestId)
  return request<Attachment>(`/issues/${issueId}/attachments`, { method: 'POST', body: form, signal })
}
export const attachDocument = (issueId: string, versionId: string, page = 1, requestId?: string) => request<Attachment>(`/issues/${issueId}/document-attachments`, json('POST', { kind: 'document', versionId, page, requestId }))
export const createConversation = (id: string) => request<Conversation>(`/buildings/${id}/conversations`, json('POST', { title: 'Ny konversation' }))
export const getMessages = (id: string, signal?: AbortSignal) => request<Message[]>(`/conversations/${id}/messages`, { signal })
export const getVisualContext = (id: string, signal?: AbortSignal) => request<VisualContext>(`/visual-context/${id}`, { signal })
export const visualContextImageUrl = (id: string) => `${ROOT}/visual-context/${encodeURIComponent(id)}/image`
export const cancelMessage = (id: string) => request<Message>(`/messages/${id}/cancel`, json('POST', {}))
export const getProposals = (id: string) => request<Proposal[]>(`/buildings/${id}/proposals`)
export const analyzeDocuments = (id: string, versionIds: string[], type: 'report' | 'drawing-to-model' | 'model-analysis', parameters?: Record<string, unknown>) => request<Job>(`/buildings/${id}/analysis-jobs`, json('POST', { versionIds, type, ...(parameters ? { parameters } : {}) }))
export type Capabilities = { drawingToModel: boolean; reportAnalysis: string; modelAnalysis?: boolean; devEndpoints: boolean; modelFormat?: string }
export const getCapabilities = () => request<Capabilities>('/capabilities')
export const updateProposal = (proposal: Proposal) => request<Proposal>(`/proposals/${proposal.id}`, json('PATCH', { title: proposal.title, description: proposal.description, ...(proposal.proposalType === 'model' ? { modelDefinition: proposal.modelDefinition } : { location: proposal.location }), entityRevision: proposal.entityRevision }))
export const reviewProposal = (id: string, action: 'accept' | 'reject', entityRevision: number) => request<Proposal>(`/proposals/${id}/${action}`, json('POST', { entityRevision }))
export const getAnnotations = <T>(versionId: string, page: number) => request<T[]>(`/document-versions/${versionId}/pages/${page}/annotations`)
export const saveAnnotation = <T>(versionId: string, page: number, draft: unknown) => request<T>(`/document-versions/${versionId}/pages/${page}/annotations`, json('POST', draft))
export const deleteAnnotation = (id: string, entityRevision: number) => request<void>(`/annotations/${id}?entityRevision=${entityRevision}`, { method: 'DELETE' })
export const getCalibration = <T>(versionId: string, page: number) => request<T | null>(`/document-versions/${versionId}/pages/${page}/calibration`)
export const saveCalibration = <T>(versionId: string, page: number, draft: unknown) => request<T>(`/document-versions/${versionId}/pages/${page}/calibration`, json('PUT', draft))
export const saveMeasurement = <T>(versionId: string, page: number, draft: unknown) => request<T>(`/document-versions/${versionId}/pages/${page}/measurements`, json('POST', draft))
export const getMeasurements = <T>(versionId: string, page: number) => request<T[]>(`/document-versions/${versionId}/pages/${page}/measurements`)
export const getAlignments = <T>(baseId: string, overlayId: string, basePage = 1, overlayPage = 1) => request<T[]>(`/revision-alignments?baseVersionId=${encodeURIComponent(baseId)}&overlayVersionId=${encodeURIComponent(overlayId)}&basePage=${basePage}&overlayPage=${overlayPage}`)
export const saveAlignment = <T>(draft: unknown) => request<T>('/revision-alignments', json('POST', draft))

export type StreamEvent = { conversationId: string; messageId: string; requestId: string; citations?: ChatSource[]; token?: string; error?: string; status?: string; message?: Message; mode?: string; searchScope?: SearchScope; searchCoverage?: SearchCoverage; toolResults?: Message['toolResults']; issueContext?: Message['issueContext']; visualContext?: VisualContext }
/** Handles CRLF, multi-line SSE, partial UTF-8 and a final frame without a blank line. */
export async function streamMessage(conversationId: string, body: { message: string; requestId: string; versionIds?: string[]; issueId?: string; visualContextId?: string; objectRef?: ObjectRef; focusRef?: ObjectRef; includeNotes?: boolean; noteScope?: 'auto' | 'linked' | 'project' }, onEvent: (event: string, data: StreamEvent) => void, signal: AbortSignal) {
  const response = await fetch(`${ROOT}/conversations/${conversationId}/messages/stream`, { credentials: 'include', ...json('POST', body), signal })
  if (!response.ok || !response.body) {
    const error = await response.json().catch(() => ({}))
    throw new ApiError(typeof error.detail === 'string' ? error.detail : `Kunde inte starta svaret (${response.status}).`, response.status)
  }
  const reader = response.body.getReader(); const decoder = new TextDecoder(); let buffer = ''; let terminal = false
  const consume = (frame: string) => {
    let event = 'message'; const data: string[] = []
    for (const line of frame.split('\n')) { if (line.startsWith('event:')) event = line.slice(6).trim(); if (line.startsWith('data:')) data.push(line.slice(5).trimStart()) }
    if (!data.length) return
    const parsed = JSON.parse(data.join('\n')) as StreamEvent
    if (event === 'done') terminal = true
    onEvent(event, parsed)
  }
  try {
    while (true) {
      const chunk = await reader.read(); buffer = (buffer + decoder.decode(chunk.value, { stream: !chunk.done })).replace(/\r\n/g, '\n')
      let boundary: number
      while ((boundary = buffer.indexOf('\n\n')) >= 0) { consume(buffer.slice(0, boundary)); buffer = buffer.slice(boundary + 2) }
      if (chunk.done) { if (buffer.trim()) consume(buffer); break }
    }
    if (!terminal) throw new ApiError('Anslutningen bröts innan svaret bekräftades. Öppna konversationen igen för att kontrollera sparad status.', 0)
  } finally { reader.releaseLock() }
}
