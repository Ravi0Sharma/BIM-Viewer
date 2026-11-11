import { expect, it } from 'vitest'
import { modelViewSources } from '../utils/modelViewSources'
import type { Model, ModelViewTarget } from '../types'

const models: Model[] = ['a', 'b'].map(id => ({ id, title: id, discipline: '', currentVersionId: `${id}2`, versions: [
  { id: `${id}1`, modelId: id, revision: 'R1', filename: `${id}.ifc`, status: 'ready', indexGenerationId: `${id}-new-generation` },
  { id: `${id}2`, modelId: id, revision: 'R2', filename: `${id}.ifc`, status: 'ready', indexGenerationId: `${id}-current` },
] }))
const target: ModelViewTarget = { kind: 'model', modelVersionId: 'a1', indexGenerationId: 'a-old', point: [123, 4, 56], visibleModelVersionIds: ['a1', 'b1'], modelGenerations: { a1: 'a-old', b1: 'b-old' } }

it('opens every frozen revision and generation after reindexing and new versions', () => {
  const result = modelViewSources(models, target)
  expect(result.warning).toBeUndefined()
  expect(result.sources.map(source => [source.id, source.manifestUrl])).toEqual([
    ['a1', '/api/v1/model-versions/a1/manifest?generationId=a-old'],
    ['b1', '/api/v1/model-versions/b1/manifest?generationId=b-old'],
  ])
  expect(target.point).toEqual([123, 4, 56])
})
it('never substitutes current content for missing saved versions or unknown generations', () => {
  expect(modelViewSources(models.slice(1), target).sources).toEqual([])
  expect(modelViewSources(models, { ...target, indexGenerationId: undefined, modelGenerations: undefined }).sources).toEqual([])
  const legacy = modelViewSources(models, { ...target, modelGenerations: undefined })
  expect(legacy.sources.map(source => source.id)).toEqual(['a1'])
  expect(legacy.warning).toContain('generationer är okända')
})
