import { describe, expect, it } from 'vitest'
import { chatContextItems, resolveChatScope } from '../utils/chatContext'
import type { Model, WorkspaceDocument } from '../types'

const documents: WorkspaceDocument[] = [{
  id: 'drawing', title: 'Planritning', kind: 'drawing', discipline: 'A', currentVersionId: 'pdf-current',
  versions: [
    { id: 'pdf-old', documentId: 'drawing', revision: 'A', filename: 'plan.pdf', pageCount: 1, status: 'ready', indexStatus: 'ready', createdAt: '' },
    { id: 'pdf-current', documentId: 'drawing', revision: 'B', filename: 'plan.pdf', pageCount: 1, status: 'ready', indexStatus: 'ready', createdAt: '' },
    { id: 'pdf-failed', documentId: 'drawing', revision: 'C', filename: 'plan.pdf', pageCount: 0, status: 'failed', indexStatus: 'failed', createdAt: '' },
  ],
}]
const models: Model[] = [{
  id: 'ifc', title: 'Arkitektur', discipline: 'A', currentVersionId: 'model-current',
  versions: [
    { id: 'model-old', modelId: 'ifc', revision: '1', filename: 'model.ifc', status: 'ready' },
    { id: 'model-current', modelId: 'ifc', revision: '2', filename: 'model.ifc', status: 'ready' },
    { id: 'model-processing', modelId: 'ifc', revision: '3', filename: 'model.ifc', status: 'processing' },
  ],
}]

describe('chat project context', () => {
  const items = chatContextItems(documents, models)

  it('includes current ready PDF and model revisions regardless of open tabs or visibility', () => {
    expect(resolveChatScope('all', items, ['pdf-old'], [], [])).toEqual(['pdf-current', 'model-current'])
    expect(items).toHaveLength(6)
  })

  it('keeps exact active and open revisions and excludes unfinished or unknown IDs', () => {
    expect(resolveChatScope('active', items, ['pdf-old', 'model-current', 'model-processing', 'missing'], [], [])).toEqual(['pdf-old', 'model-current'])
    expect(resolveChatScope('open', items, [], ['pdf-old', 'pdf-current', 'pdf-old'], [])).toEqual(['pdf-old', 'pdf-current'])
  })

  it('preserves an empty active, open or manual scope without broadening to the project', () => {
    for (const mode of ['active', 'open', 'manual'] as const) expect(resolveChatScope(mode, items, [], [], [])).toEqual([])
  })

  it('uses the most recent ready revision when no current pointer exists', () => {
    const unpointed = chatContextItems(documents.map(document => ({ ...document, currentVersionId: null })), models.map(model => ({ ...model, currentVersionId: null })))
    expect(resolveChatScope('all', unpointed, [], [], [])).toEqual(['pdf-current', 'model-current'])
  })

  it('does not replace an explicit unfinished current revision with another revision', () => {
    const unfinished = chatContextItems(documents.map(document => ({ ...document, currentVersionId: 'pdf-failed' })), models.map(model => ({ ...model, currentVersionId: 'model-processing' })))
    expect(resolveChatScope('all', unfinished, [], [], [])).toEqual([])
  })
})
