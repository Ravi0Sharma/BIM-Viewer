import type { Message } from '../types'

// Retry is a new search. Preserve exact file revisions and explicit empty scope.
export function chatRetryInput(message: Message, messages: Message[]): Message['retryInput'] | null {
  if (!['streaming', 'interrupted', 'failed', 'incomplete'].includes(message.status)) return null
  if (message.retryInput) {
    const input = structuredClone(message.retryInput)
    if (message.searchScope?.versionIds.length) input.versionIds = [...message.searchScope.versionIds]
    input.visualContextId ??= message.visualContext?.id
    return input
  }
  const scope = message.searchScope
  const question = message.requestId && messages.find(row => row.role === 'user' && row.requestId === message.requestId)
  // Older empty scopes cannot distinguish all-project notes from explicit [].
  if (!question || !scope?.versionIds.length || message.mode === 'calculation') return null
  return { message: question.content, visualContextId: message.visualContext?.id ?? question.visualContext?.id, versionIds: [...scope.versionIds], objectRef: scope.objectRef ?? undefined, focusRef: scope.focusRef ?? undefined,
    includeNotes: scope.includeNotes, noteScope: scope.noteScope === 'project' ? 'project' : 'linked', issueId: message.issueContext?.id }
}
