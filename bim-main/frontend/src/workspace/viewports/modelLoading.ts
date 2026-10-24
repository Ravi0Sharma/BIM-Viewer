import { SceneModel, Viewer, XKTLoaderPlugin } from '@xeokit/xeokit-sdk'
import { LoadWork } from './loadWork'
import { meshObjects } from './meshStream'
import { prepareMeshGeometry } from './meshGeometry'
import type { ModelManifest, ModelObject, ModelSource } from './types'

export type LoadedModel = { source: ModelSource; manifest: ModelManifest; model: SceneModel; objects: Map<string, ModelObject> }
export const sourceIdentity = (source: ModelSource) => `${source.id}:${source.manifestUrl ?? ''}:${source.artifactUrl ?? ''}:${source.manifest?.indexGenerationId ?? ''}`
export const sourceGeneration = (entry: LoadedModel | undefined) => entry?.manifest.indexGenerationId ?? (entry?.source.manifestUrl ? new URL(entry.source.manifestUrl, window.location.href).searchParams.get('generationId') ?? undefined : undefined)

// This bounds retained CPU geometry, not total browser/GPU memory. Only one spare.
export const MODEL_CACHE_BYTES = 256 * 1024 * 1024
export const MODEL_CACHE_MS = 30000
type Job = { source: ModelSource; abort: AbortController; work: LoadWork; promise: Promise<LoadedModel>; entry?: LoadedModel; ready: boolean; bytes: number; used: number; expiry?: ReturnType<typeof setTimeout> }
function destroy(model: SceneModel) {
  if (!(model as SceneModel & { destroyed: boolean }).destroyed) model.destroy()
}
function localUrl(url: string) {
  const target = new URL(url, window.location.href)
  if (target.origin !== window.location.origin) throw new Error('Modellfiler måste hämtas från projektets server.')
  return target.toString()
}
async function fetchFile(url: string, signal: AbortSignal) {
  const response = await fetch(localUrl(url), { credentials: 'include', signal })
  if (!response.ok) throw new Error(`Kunde inte läsa modellen (${response.status}).`)
  return response
}

/** Owns staged/cached models across React selection changes; active views survive errors. */
export class ModelLoading {
  private jobs = new Map<string, Job>()
  private wanted = new Set<string>()
  private wantedVersions = new Set<string>()
  private active = new Map<string, LoadedModel>()
  private clock = 0
  private closed = false
  private foreground = true
  constructor(private viewer: Viewer) {}

  select(sources: ModelSource[], foreground = true) {
    this.foreground = foreground
    this.wanted = new Set(sources.map(sourceIdentity))
    this.wantedVersions = new Set(sources.map(source => source.id))
    for (const [key, job] of this.jobs) {
      const wanted = this.wanted.has(key)
      job.work.setPriority(wanted && foreground ? 'user-visible' : 'background')
      if (wanted) { job.used = ++this.clock; clearTimeout(job.expiry); job.expiry = undefined }
      else if (!this.isActive(job) && sources.some(source => source.id === job.source.id)) this.drop(key, job)
    }
    this.trim()
  }

  get(source: ModelSource): Promise<LoadedModel> {
    if (this.closed) return Promise.reject(new DOMException('Visaren stängdes.', 'AbortError'))
    const key = sourceIdentity(source)
    const previous = this.jobs.get(key)
    if (previous) return previous.promise
    const abort = new AbortController()
    const job: Job = { source, abort, work: new LoadWork(abort.signal, this.foreground ? 'user-visible' : 'background'), promise: undefined!, ready: false, bytes: 0, used: ++this.clock }
    this.jobs.set(key, job)
    job.promise = this.load(job).then(entry => {
      abort.signal.throwIfAborted(); job.entry = entry; job.ready = true; this.trim(); return entry
    }).catch(error => { this.drop(key, job); throw error })
    // A deselected request may no longer have a React consumer.
    void job.promise.catch(() => {})
    return job.promise
  }

  commit(next: Map<string, LoadedModel>) {
    const models = new Set([...next.values()].map(entry => entry.model))
    for (const entry of this.active.values()) if (!models.has(entry.model)) {
      entry.model.culled = true; entry.model.visible = false; entry.model.pickable = false; entry.model.collidable = false
      entry.model.selected = false; entry.model.highlighted = false
    }
    this.active = next
    for (const [key, job] of this.jobs) if (this.isActive(job) && !this.wanted.has(key)) this.drop(key, job)
    for (const entry of next.values()) if (!entry.model.collidable) entry.model.collidable = true
    // SDK 2.6.114's collidable setter does not invalidate its cached scene bounds.
    ;(this.viewer.scene as Viewer['scene'] & { _setAABBDirty: () => void })._setAABBDirty()
    this.trim()
  }

  cancelPending() {
    for (const [key, job] of this.jobs) if (!this.isActive(job)) this.drop(key, job)
  }

  destroy() {
    this.closed = true
    const models = new Set([...this.active.values()].map(entry => entry.model))
    this.active.clear()
    for (const [key, job] of this.jobs) { if (job.entry) models.add(job.entry.model); this.drop(key, job) }
    for (const model of models) destroy(model)
  }

  private isActive(job: Job) { return !!job.entry && [...this.active.values()].some(entry => entry.model === job.entry!.model) }
  private drop(key: string, job: Job) {
    if (this.jobs.get(key) !== job) return
    this.jobs.delete(key); clearTimeout(job.expiry); job.abort.abort()
    if (job.entry && !this.isActive(job) && ![...this.jobs.values()].some(other => other.entry?.model === job.entry!.model)) destroy(job.entry.model)
  }
  private trim() {
    const spare = [...this.jobs].filter(([key, job]) => !this.wanted.has(key) && !this.isActive(job)).sort((a, b) => b[1].used - a[1].used)
    for (const [index, [key, job]] of spare.entries()) {
      const replaced = this.wantedVersions.has(job.source.id)
      if (index || replaced || job.bytes > MODEL_CACHE_BYTES || (job.entry && (job.entry.manifest.format !== 'mesh-json' || !sourceGeneration(job.entry)))) { this.drop(key, job); continue }
      if (!job.expiry) job.expiry = setTimeout(() => this.drop(key, job), MODEL_CACHE_MS)
    }
  }

  private async load(job: Job): Promise<LoadedModel> {
    const { source, abort, work } = job; const signal = abort.signal
    await work.checkpoint(true)
    const manifestUrl = new URL(localUrl(source.manifestUrl ?? `/api/v1/model-versions/${source.id}/manifest`))
    manifestUrl.searchParams.set('view', 'viewer')
    const manifest = source.manifest ?? await (await fetchFile(manifestUrl.toString(), signal)).json() as ModelManifest
    await work.checkpoint(true)
    const generationId = manifest.indexGenerationId ?? (source.manifestUrl ? new URL(source.manifestUrl, window.location.href).searchParams.get('generationId') : null)
    const reusable = [...this.active.values(), ...[...this.jobs.values()].filter(other => other.ready).flatMap(other => other.entry ? [other.entry] : [])].find(entry => entry.source.id === source.id && generationId && sourceGeneration(entry) === generationId)
    if (reusable) {
      for (const object of reusable.objects.values()) {
        const pause = work.checkpoint(); if (pause) await pause
        job.bytes += (object.positions?.length ?? 0) * 8 + (object.indices?.length ?? 0) * (object.indices instanceof Uint32Array ? 4 : 2)
      }
      return { ...reusable, source }
    }
    const url = source.artifactUrl ?? manifest.artifactUrl ?? `/api/v1/model-versions/${source.id}/artifact`
    const sceneId = source.id + (generationId ? `:${encodeURIComponent(generationId)}` : '')
    const objectMap = new Map<string, ModelObject>()
    if (manifest.format === 'mesh-json') {
      const response = await fetchFile(url, signal)
      await work.checkpoint(true)
      const model = new SceneModel(this.viewer.scene, { id: `model:${sceneId}`, isModel: true, culled: true, visible: false, pickable: false, collidable: false, edges: true, dtxEnabled: false, maxGeometryBatchSize: 250000 })
      const entry: LoadedModel = { source, manifest, model, objects: objectMap }; job.entry = entry
      let index = 0; let batchVertices = 0
      for await (const object of meshObjects(response, signal, work)) {
        const pause = work.checkpoint(); if (pause) await pause
        if (!object.positions?.length || !object.indices?.length) continue
        const meshId = `mesh:${sceneId}:${index++}`; const entityId = `object:${sceneId}:${object.id}`
        const geometry = await prepareMeshGeometry(object, work)
        job.bytes += geometry.positions.byteLength + geometry.indices.byteLength
        if (!this.wanted.has(sourceIdentity(source)) && job.bytes > MODEL_CACHE_BYTES) { abort.abort(); signal.throwIfAborted() }
        const config = { id: meshId, primitive: 'triangles', ...geometry, color: object.color ?? [.75, .78, .79], opacity: object.opacity ?? 1 }
        const accepted = model.createMesh(config as unknown as Parameters<SceneModel['createMesh']>[0])
        if (!accepted) throw new Error(`Kunde inte skapa geometri för ${object.name}.`)
        model.createEntity({ id: entityId, meshIds: [meshId], isObject: true, edges: true })
        objectMap.set(entityId, object)
        batchVertices += geometry.positions.length / 3
        if (batchVertices >= 250000) {
          await work.checkpoint(true)
          // Flush bounded batches instead of finalizing the entire model at once.
          ;(model as SceneModel & { preFinalize: () => void }).preFinalize()
          batchVertices = 0
        }
      }
      await work.checkpoint(true)
      if (!objectMap.size) throw new Error('Modellen saknar läsbar 3D-geometri.')
      model.finalize()
      return entry
    }
    if (manifest.format !== 'xkt') throw new Error('Modellformatet stöds inte av denna visare.')
    const bytes = await (await fetchFile(url, signal)).arrayBuffer()
    await work.checkpoint(true)
    const loader = new XKTLoaderPlugin(this.viewer, { id: `xkt:${source.id}` })
    let model: SceneModel
    const options = { id: `model:${sceneId}`, xkt: bytes, globalizeObjectIds: true, culled: true, visible: false, pickable: false, collidable: false, edges: true, dtxEnabled: false }
    try { model = loader.load(options) }
    catch (error) { loader.destroy(); throw error }
    const entry: LoadedModel = { source, manifest, model, objects: objectMap }; job.entry = entry; job.bytes = Infinity
    let loadedId: string | undefined; let errorId: string | undefined
    let rejectLoad: (reason: unknown) => void
    const cancelled = () => rejectLoad(signal.reason)
    try {
      await new Promise<void>((resolve, reject) => {
        rejectLoad = reject
        loadedId = model.on('loaded', () => resolve())
        errorId = model.on('error', message => reject(new Error(message)))
        signal.addEventListener('abort', cancelled, { once: true })
        if (signal.aborted) cancelled()
      })
    } finally {
      if (loadedId) model.off(loadedId); if (errorId) model.off(errorId)
      signal.removeEventListener('abort', cancelled); loader.destroy()
    }
    const metadata = new Map<string, ModelObject>()
    for (const object of manifest.objects) {
      const pause = work.checkpoint(); if (pause) await pause
      metadata.set(object.id, object)
    }
    for (const [id, entity] of Object.entries(model.objects)) {
      const pause = work.checkpoint(); if (pause) await pause
      const originalId = entity.originalSystemId || id
      objectMap.set(id, metadata.get(originalId) ?? { id: originalId, name: originalId, type: 'Objekt' })
    }
    return entry
  }
}

/** Hidden/staged/cache models must never expand fit/section bounds. */
export function activeModelBounds(models: Map<string, LoadedModel>): number[] {
  const bounds = [Infinity, Infinity, Infinity, -Infinity, -Infinity, -Infinity]
  for (const entry of models.values()) for (let axis = 0; axis < 3; axis++) {
    bounds[axis] = Math.min(bounds[axis], entry.model.aabb[axis])
    bounds[axis + 3] = Math.max(bounds[axis + 3], entry.model.aabb[axis + 3])
  }
  return bounds
}
