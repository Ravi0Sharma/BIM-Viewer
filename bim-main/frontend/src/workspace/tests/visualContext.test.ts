import { describe, expect, it } from 'vitest'
import { assertVisualScope, objectRefForQuestion } from '../utils/visualContext'
import { chatRetryInput } from '../utils/chatRetry'
import type { Message, VisualCaptureInput, VisualContext } from '../types'

const capture: VisualCaptureInput = { kind: 'model', captureId: 'capture', capturedAt: '2026-10-23T12:00:00Z', imageDataUrl: 'data:image/png;base64,eA==', models: [{ versionId: 'a', indexGenerationId: 'generation-a' }, { versionId: 'b', indexGenerationId: 'generation-b' }], filters: {} }
describe('visual capture scope', () => {
  it('preserves local and qualified object questions, widens only supported whole-model inventory', () => {
    const object = { versionId: 'a', objectId: 'wall', indexGenerationId: 'generation-a' }
    for (const question of ['Hur många fönster finns?', 'Hur många våningar finns?', 'Hur många rör finns och ser du problem med rören?', 'Räkna alla rör i valda modeller.', 'Summera Qto_WallBaseQuantities.NetVolume för alla väggar']) expect(objectRefForQuestion(question, object)).toBeUndefined()
    for (const question of ['Vilka rapporterade problem finns för detta objekt?', 'Hur många dörrar finns på våning 2?', 'Räkna rör inom detta objekt', 'Vad är materialet?', 'Vad ser du här?', 'Hur många rör finns för detta objekt och ser du problem?', 'Hur många rör finns och vilka problem finns för detta objekt?', 'Hur många dörrar finns på våning 2 och ser du problem?']) expect(objectRefForQuestion(question, object)).toEqual(object)
    expect(() => assertVisualScope(capture, ['a', 'b'], object)).toThrow('bilden visar flera')
  })
  it('accepts complete matching scope, never removes extra model pixels', () => {
    expect(() => assertVisualScope(capture, ['a', 'b', 'document'])).not.toThrow()
    expect(() => assertVisualScope(capture, ['a'])).toThrow('utanför frågans urval')
    expect(() => assertVisualScope(capture, [])).toThrow('utanför frågans urval')
    expect(() => assertVisualScope(capture, undefined)).not.toThrow()
  })
  it('rejects unknown scene generation and unbound empty captures', () => {
    expect(() => assertVisualScope({ ...capture, models: [] })).toThrow('identifierat underlag')
    expect(() => assertVisualScope({ ...capture, models: [{ versionId: 'a', indexGenerationId: '' }] })).toThrow('generation är okänd')
  })
  it('checks the exact document revision, independent of other searchable files', () => {
    const drawing: VisualCaptureInput = { ...capture, kind: 'drawing', models: [], drawing: { versionId: 'old', page: 2, rotation: 90, crop: [0, 0, 600, 800] } }
    expect(() => assertVisualScope(drawing, ['current'])).toThrow('utanför frågans urval')
    expect(() => assertVisualScope(drawing, ['old', 'model'])).not.toThrow()
  })
  it('retries immutable image reference even after current view changes', () => {
    const visualContext: VisualContext = { ...capture, id: 'frozen', image: { sha256: 'hash', mimeType: 'image/png', width: 10, height: 20, byteSize: 90, url: '/frozen' } }
    const answer: Message = { id: 'answer', role: 'assistant', content: 'Partial', status: 'interrupted', citations: [], visualContext, searchScope: { versionIds: ['a', 'b'] }, retryInput: { message: 'What is here?' } }
    expect(chatRetryInput(answer, [])).toMatchObject({ visualContextId: 'frozen', versionIds: ['a', 'b'] })
    expect(answer.retryInput).not.toHaveProperty('visualContextId')
  })
})
