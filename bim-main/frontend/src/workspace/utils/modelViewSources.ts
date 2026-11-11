import * as api from '../api'
import { modelVersion, type Model, type ModelViewTarget } from '../types'
import type { ModelManifest, ModelSource } from '../viewports/types'

/** Saved identities must never fall back to a current revision or generation. */
export function modelViewSources(models: Model[], target: ModelViewTarget | null): { sources: ModelSource[]; warning?: string } {
  if (target) {
    const anchorGeneration = target.indexGenerationId ?? target.modelGenerations?.[target.modelVersionId]
    if (!anchorGeneration) return { sources: [], warning: 'Den sparade platsens modellgeneration är okänd. Underlaget kan inte återställas säkert.' }
    const ids = [...new Set([target.modelVersionId, ...(target.visibleModelVersionIds ?? [])])]
    const sources: ModelSource[] = []
    let warning: string | undefined
    for (const id of ids) {
      const owner = models.find(model => model.versions.some(version => version.id === id))
      const version = owner?.versions.find(version => version.id === id)
      const generation = id === target.modelVersionId ? anchorGeneration : target.modelGenerations?.[id]
      if (!generation && id !== target.modelVersionId) {
        warning = 'Äldre sparad vy: övriga modellers generationer är okända och visas inte.'
        continue
      }
      if (!owner || !version || version.status !== 'ready') return { sources: [], warning: 'En sparad modellrevision är inte tillgänglig. Ingen aktuell revision ersätter den.' }
      sources.push({ id, name: `${owner.name || owner.title || 'Modell'} · ${version.revision}`, discipline: owner.discipline, manifestUrl: api.modelManifestUrl(id, generation), artifactUrl: api.modelArtifactUrl(id, generation) })
    }
    return { sources, warning }
  }
  return { sources: models.flatMap(model => {
    const version = modelVersion(model)
    const generation = version?.indexGenerationId ?? undefined
    return version?.status === 'ready' ? [{ id: version.id, name: `${model.name || model.title || 'Modell'} · ${version.revision}`, discipline: model.discipline, manifestUrl: api.modelManifestUrl(version.id, generation), artifactUrl: generation ? api.modelArtifactUrl(version.id, generation) : undefined, manifest: generation ? undefined : version.manifest as ModelManifest | undefined }] : []
  }) }
}
