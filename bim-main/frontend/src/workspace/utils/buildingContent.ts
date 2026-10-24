import type { Model, PlanPageLink, Workspace, WorkspaceDocument } from '../types'

export const UNLINKED_LEVEL = '__unlinked'

export type ContentVersion = {
  id: string; revision: string; filename: string; status: string
  indexStatus?: string; indexGenerationId?: string | null
}
type VersionedContent<T extends ContentVersion> = { currentVersionId?: string | null; versions: readonly T[] }
type SearchableContent<T extends ContentVersion> = VersionedContent<T> & { title: string; name?: string }
export type ContentStatus = { label: string; tone: 'ready' | 'processing' | 'failed' | 'neutral' }

// A ready historical version is not necessarily the published current version.
export function publishedVersion<T extends ContentVersion>(file: VersionedContent<T>): T | undefined {
  return file.versions.find(version => version.id === file.currentVersionId && version.status === 'ready')
}

// Workspace versions are ordered by sequence by the server.
export function latestVersion<T extends ContentVersion>(file: VersionedContent<T>): T | undefined {
  return file.versions.at(-1)
}

export function versionStatus(version?: ContentVersion): ContentStatus {
  if (!version) return { label: 'Ingen revision', tone: 'neutral' }
  if (version.status === 'ready') {
    if (version.indexStatus === 'failed') return { label: 'Öppningsbar · indexering misslyckades', tone: 'failed' }
    if (['queued', 'pending'].includes(version.indexStatus ?? '')) return { label: 'Öppningsbar · indexering i kö', tone: 'processing' }
    if (['running', 'processing'].includes(version.indexStatus ?? '')) return { label: 'Öppningsbar · indexering pågår', tone: 'processing' }
    return { label: 'Öppningsbar', tone: 'ready' }
  }
  if (version.status === 'cancelled') return { label: 'Avbruten', tone: 'failed' }
  if (version.status === 'failed' || version.indexStatus === 'failed') return { label: 'Bearbetning misslyckades', tone: 'failed' }
  if (version.status === 'queued' || version.status === 'pending' || version.indexStatus === 'queued' || version.indexStatus === 'pending') return { label: 'I kö', tone: 'processing' }
  if (version.status === 'processing' || version.status === 'running' || version.indexStatus === 'running') return { label: 'Bearbetas', tone: 'processing' }
  if (version.status === 'uploaded') return { label: 'Uppladdad', tone: 'processing' }
  return { label: 'Status okänd', tone: 'neutral' }
}

export function contentSearch<T extends ContentVersion>(file: SearchableContent<T>, query: string) {
  const normalized = query.trim().toLocaleLowerCase('sv')
  const titleMatch = !normalized || `${file.title} ${file.name ?? ''}`.toLocaleLowerCase('sv').includes(normalized)
  const matchingVersions = normalized ? file.versions.filter(version => version.filename.toLocaleLowerCase('sv').includes(normalized)) : []
  return { matches: titleMatch || matchingVersions.length > 0, titleMatch, matchingVersions }
}

export function confirmedPlanPages(file: WorkspaceDocument): PlanPageLink[] {
  return (file.planPages ?? []).filter(link => link.confirmed && link.documentId === file.id && link.levelIds.length > 0 && file.versions.some(version => version.id === link.versionId && version.status === 'ready' && Number.isInteger(link.page) && link.page >= 1 && link.page <= version.pageCount))
}

export function currentPlanPages(file: WorkspaceDocument): PlanPageLink[] {
  const current = publishedVersion(file)
  return current ? confirmedPlanPages(file).filter(link => link.versionId === current.id) : []
}

export function matchesContentLevel(file: { levelId?: string | null } | WorkspaceDocument, levelId: string): boolean {
  if (!levelId) return true
  const currentLinks = 'planPages' in file ? currentPlanPages(file as WorkspaceDocument) : []
  return levelId === UNLINKED_LEVEL ? !file.levelId && currentLinks.length === 0 : file.levelId === levelId || currentLinks.some(link => link.levelIds.includes(levelId))
}

export function buildingContentGroups(workspace: Workspace, query = '', levelId = '') {
  const matches = (file: Model | WorkspaceDocument) => matchesContentLevel(file, levelId) && contentSearch<ContentVersion>(file, query).matches
  return {
    models: workspace.models.filter(matches),
    drawings: workspace.documents.filter(file => file.kind === 'drawing' && matches(file)),
    documents: workspace.documents.filter(file => file.kind !== 'drawing' && matches(file)),
  }
}
