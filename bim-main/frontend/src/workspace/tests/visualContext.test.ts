import { describe, expect, it } from 'vitest'
import { hasGraphResult, objectRefForQuestion } from '../utils/visualContext'
import { chatRetryInput } from '../utils/chatRetry'
import type { Message, VisualCaptureInput, VisualContext } from '../types'

const capture: VisualCaptureInput = { kind: 'model', captureId: 'capture', capturedAt: '2026-10-23T12:00:00Z', imageDataUrl: 'data:image/png;base64,eA==', models: [{ versionId: 'a', indexGenerationId: 'generation-a' }, { versionId: 'b', indexGenerationId: 'generation-b' }], filters: {} }
describe('chat object scope and legacy image retry', () => {
  it('preserves local and qualified object questions, widens only supported whole-model inventory', () => {
    const object = { versionId: 'a', objectId: 'wall', indexGenerationId: 'generation-a' }
    for (const question of ['Hur många fönster finns?', 'Hur många våningar finns?', 'Hur många rör finns och ser du problem med rören?', 'Räkna alla rör i valda modeller.', 'Summera Qto_WallBaseQuantities.NetVolume för alla väggar']) expect(objectRefForQuestion(question, object)).toBeUndefined()
    for (const question of ['Vilka rapporterade problem finns för detta objekt?', 'Hur många dörrar finns på våning 2?', 'Räkna rör inom detta objekt', 'Vad är materialet?', 'Vad ser du här?', 'Hur många rör finns för detta objekt och ser du problem?', 'Hur många rör finns och vilka problem finns för detta objekt?', 'Hur många dörrar finns på våning 2 och ser du problem?']) expect(objectRefForQuestion(question, object)).toEqual(object)
  })
  it('retries immutable image reference even after current view changes', () => {
    const visualContext: VisualContext = { ...capture, id: 'frozen', image: { sha256: 'hash', mimeType: 'image/png', width: 10, height: 20, byteSize: 90, url: '/frozen' } }
    const answer: Message = { id: 'answer', role: 'assistant', content: 'Partial', status: 'interrupted', citations: [], visualContext, searchScope: { versionIds: ['a', 'b'] }, retryInput: { message: 'What is here?' } }
    expect(chatRetryInput(answer, [])).toMatchObject({ visualContextId: 'frozen', versionIds: ['a', 'b'] })
    expect(answer.retryInput).not.toHaveProperty('visualContextId')
  })
  it('preserves the wall anchor when relation questions share a whole-model count', () => {
    const object = { versionId: 'a', objectId: 'wall', indexGenerationId: 'generation-a' }
    for (const question of [
      'Hur många fönster har väggen och hur många rör finns?',
      'Hur många rör finns och hur många dörrar finns i väggen?',
      'Räkna fönster på den här väggen samt räkna alla rör.',
      'Antal dörrar i den valda väggen och hur många våningar finns?',
    ]) expect(objectRefForQuestion(question, object)).toEqual(object)
    expect(objectRefForQuestion('Hur många fönster har väggen och hur många rör finns?')).toBeUndefined()
  })
  it('identifies graph evidence in direct, mixed and interrupted answers before offering review', () => {
    const answer: Message = { id: 'graph', role: 'assistant', content: 'Resultat', status: 'completed', citations: [],
      searchScope: { versionIds: ['a'], structuredQuery: { graph: { startObjectIds: ['wall'] } } } }
    expect(hasGraphResult(answer)).toBe(true)
    const mixed: Message = { ...answer, searchScope: { versionIds: ['a'] }, searchCoverage: { queryKind: 'mixed' },
      toolResults: [{ kind: 'ifc-query', coverage: { queryKind: 'structured' } }, { kind: 'ifc-query', coverage: { queryKind: 'graph' } }] }
    expect(hasGraphResult(mixed)).toBe(true)
    expect(hasGraphResult({ ...mixed, status: 'interrupted' } as Message)).toBe(true)
    expect(hasGraphResult({ searchCoverage: { queryKind: 'graph' } })).toBe(true)
    expect(hasGraphResult({ searchCoverage: { queryKind: 'rag', calculationFallback: {
      scope: { versionIds: ['a'], structuredQuery: { graph: {} } },
    } } })).toBe(true)
    expect(hasGraphResult({ ...mixed, toolResults: [{ coverage: { queryKind: 'structured' } }] })).toBe(false)
    expect(hasGraphResult({})).toBe(false)
  })
})
