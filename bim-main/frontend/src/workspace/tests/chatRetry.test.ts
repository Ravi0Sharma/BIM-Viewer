import { describe, expect, it } from 'vitest'
import { chatRetryInput } from '../utils/chatRetry'
import type { Message } from '../types'

const answer: Message = { id: 'answer', role: 'assistant', content: 'Delvis svar', status: 'interrupted', citations: [], requestId: 'old' }
const question: Message = { id: 'question', role: 'user', content: 'Ursprungsfråga', status: 'completed', citations: [], requestId: 'old' }

describe('chat retry scope', () => {
  it('retains explicit empty scope versus all-project notes, and structured query', () => {
    const retryInput = { message: 'Räkna', includeNotes: true, noteScope: 'project' as const, structuredQuery: { operation: 'count' } }
    expect(chatRetryInput({ ...answer, retryInput }, [])).toEqual(retryInput)
    expect(chatRetryInput({ ...answer, retryInput: { ...retryInput, versionIds: [] } }, [])?.versionIds).toEqual([])
  })
  it('freezes originally resolved file revisions without changing the original request', () => {
    const message = { ...answer, retryInput: { message: 'Fråga', issueId: 'old-issue' }, searchScope: { versionIds: ['old-version'] } }
    expect(chatRetryInput(message, [])).toEqual({ message: 'Fråga', issueId: 'old-issue', versionIds: ['old-version'] })
    expect(message.retryInput).not.toHaveProperty('versionIds')
  })
  it('reconstructs known legacy scope and exact object from matching question only', () => {
    const objectRef = { versionId: 'old-version', objectId: 'wall', indexGenerationId: 'old-generation' }
    const message = { ...answer, searchScope: { versionIds: ['old-version'], objectRef, includeNotes: false, noteScope: 'linked' }, issueContext: { id: 'old-issue' } }
    expect(chatRetryInput(message, [question])).toEqual({ message: 'Ursprungsfråga', versionIds: ['old-version'], objectRef, includeNotes: false, noteScope: 'linked', issueId: 'old-issue' })
    expect(chatRetryInput(message, [{ ...question, requestId: 'other' }])).toBeNull()
  })
  it('never guesses ambiguous legacy scope or structured calculations', () => {
    expect(chatRetryInput(answer, [question])).toBeNull()
    expect(chatRetryInput({ ...answer, searchScope: { versionIds: [] } }, [question])).toBeNull()
    expect(chatRetryInput({ ...answer, mode: 'calculation', searchScope: { versionIds: ['a'] } }, [question])).toBeNull()
    expect(chatRetryInput({ ...answer, status: 'completed', retryInput: { message: 'done' } }, [])).toBeNull()
  })
  it('retains focus and the wider file scope without turning focus into a strict object filter', () => {
    const focusRef = { versionId: 'model', objectId: 'wall', indexGenerationId: 'generation' }
    const message = { ...answer, searchScope: { versionIds: ['model', 'pdf'], focusRef, includeNotes: true, noteScope: 'project' } }
    const retry = chatRetryInput(message, [question])
    expect(retry?.focusRef).toEqual(focusRef)
    expect(retry?.versionIds).toEqual(['model', 'pdf'])
    expect(retry?.objectRef).toBeUndefined()
    expect(chatRetryInput({ ...message, retryInput: { message: 'Fråga', focusRef } }, [])?.focusRef).toEqual(focusRef)
  })
})
