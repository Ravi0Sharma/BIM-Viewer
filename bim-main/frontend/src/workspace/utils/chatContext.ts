import type { Model, WorkspaceDocument } from '../types'

export type ChatScope = 'active' | 'open' | 'all' | 'manual'
export type ChatContextItem = {
  id: string; ownerId: string; title: string; revision: string; kind: 'document' | 'model'
  ready: boolean; status: string; current: boolean
}

export function chatContextItems(documents: WorkspaceDocument[], models: Model[]): ChatContextItem[] {
  return [
    ...documents.flatMap(document => {
      const currentId = document.currentVersionId ?? document.versions.filter(version => version.indexStatus === 'ready').at(-1)?.id
      return document.versions.map(version => ({
        id: version.id, ownerId: document.id, title: document.title, revision: version.revision,
        kind: 'document' as const, ready: version.indexStatus === 'ready', status: version.indexStatus,
        current: version.id === currentId,
      }))
    }),
    ...models.flatMap(model => {
      const currentId = model.currentVersionId ?? model.versions.filter(version => version.status === 'ready').at(-1)?.id
      return model.versions.map(version => ({
        id: version.id, ownerId: model.id, title: model.title, revision: version.revision,
        kind: 'model' as const, ready: version.status === 'ready', status: version.status,
        current: version.id === currentId,
      }))
    }),
  ]
}

export function resolveChatScope(mode: ChatScope, items: ChatContextItem[], activeIds: string[], openIds: string[], manualIds: string[]): string[] {
  if (mode === 'all') return items.filter(item => item.ready && item.current).map(item => item.id)
  const ids = mode === 'active' ? activeIds : mode === 'open' ? openIds : manualIds
  const ready = new Set(items.filter(item => item.ready).map(item => item.id))
  return [...new Set(ids)].filter(id => ready.has(id))
}

export function chatContextStatus(item: ChatContextItem): string {
  if (item.ready) return item.kind === 'model' ? 'Tillgänglig' : 'Indexerat'
  if (['failed', 'error'].includes(item.status)) return 'Misslyckades'
  return item.status === 'uploaded' ? 'Väntar' : 'Bearbetas'
}
