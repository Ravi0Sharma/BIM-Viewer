import type { Model, WorkspaceDocument } from '../types'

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

// The chat always searches the building's current ready revisions.
export function projectChatScope(items: ChatContextItem[]): string[] {
  return items.filter(item => item.ready && item.current).map(item => item.id)
}

// D-172: reload reopens the last chosen conversation; otherwise the newest (the API lists oldest first).
export function startConversationId(conversations: { id: string }[], savedId: string | null) {
  return conversations.find(conversation => conversation.id === savedId)?.id ?? conversations.at(-1)?.id ?? null
}
