import { Viewer, SceneModel } from '@xeokit/xeokit-sdk'
import { ModelLoading } from '@app/workspace/viewports/modelLoading.ts'
import { LoadWork } from '@app/workspace/viewports/loadWork.ts'
import { auditFormat } from './format-audit.mjs'

let metrics, measuring = false, inputActive = false, blob, current, viewer, loading
const stat = (name, elapsed) => {
  const row = metrics.phases[name] ??= { calls: 0, totalMs: 0, maxMs: 0 }
  row.calls++; row.totalMs += elapsed; row.maxMs = Math.max(row.maxMs, elapsed)
}
globalThis.__cpuMeasure = {
  sync(name, fn) { if (!measuring) return fn(); const start = performance.now(); try { return fn() } finally { stat(name, performance.now() - start) } },
  async async(name, fn) { if (!measuring) return fn(); const start = performance.now(), beforeWait = metrics.waitMs; try { return await fn() } finally { const wall = performance.now() - start; stat(name + 'Wall', wall); stat(name + 'ExcludingYield', wall - (metrics.waitMs - beforeWait)) } },
}
// CPU submission time and bytes, not asynchronous GPU execution time.
for (const prototype of [WebGLRenderingContext.prototype, WebGL2RenderingContext.prototype]) {
  for (const name of ['bufferData', 'bufferSubData']) {
    const original = prototype[name]
    prototype[name] = function (...args) {
      if (measuring) {
        const data = args[name === 'bufferData' ? 1 : 2]
        const offset = args[3] ?? 0, length = args[4]
        const bytes = typeof data === 'number' ? data : data ? (length ? length * (data.BYTES_PER_ELEMENT ?? 1) : data.byteLength - offset * (data.BYTES_PER_ELEMENT ?? 1)) : 0
        const key = typeof data === 'number' ? 'allocatedBytes' : 'submittedBytes'
        metrics.gpu[key] += bytes; metrics.gpu.calls++
      }
      return __cpuMeasure.sync(name, () => original.apply(this, args))
    }
  }
}
for (const name of ['createMesh', 'createEntity', 'preFinalize', 'finalize']) {
  const original = SceneModel.prototype[name]
  SceneModel.prototype[name] = function (...args) { return __cpuMeasure.sync(name, () => original.apply(this, args)) }
}
const checkpoint = LoadWork.prototype.checkpoint
LoadWork.prototype.checkpoint = function (...args) {
  const pause = checkpoint.apply(this, args)
  if (!pause || !measuring) return pause
  const start = performance.now()
  return pause.then(value => { metrics.waitMs += performance.now() - start; metrics.yields++; return value })
}
const actualFetch = window.fetch.bind(window)
window.fetch = (url, options) => String(url).includes('/memory-artifact') ? Promise.resolve(new Response(blob.stream(), { headers: { 'Content-Type': 'application/json' } })) : actualFetch(url, options)
const frames = (count = 2) => new Promise(resolve => { const next = () => --count <= 0 ? resolve() : requestAnimationFrame(next); requestAnimationFrame(next) })
const quantile = (values, q) => [...values].sort((a,b) => a-b)[Math.min(values.length - 1, Math.floor(values.length * q))] ?? 0
function gapSummary(values) { return { count: values.length, maxMs: Math.max(0, ...values), p95Ms: quantile(values, .95), over50: values.filter(v => v > 50).length, over100: values.filter(v => v > 100).length } }
let lastFrame = performance.now(), lastHeartbeat = performance.now()
function onFrame(now) { if (measuring) metrics.frameGaps.push(now - lastFrame); lastFrame = now; requestAnimationFrame(onFrame) }
requestAnimationFrame(onFrame)
setInterval(() => { const now = performance.now(); if (measuring) metrics.heartbeatGaps.push(now - lastHeartbeat); lastHeartbeat = now }, 50)
const observedLongTasks = []
const collectLongTasks = entries => observedLongTasks.push(...entries.map(entry => ({ startMs: entry.startTime, durationMs: entry.duration })))
const longTaskObserver = new PerformanceObserver(list => collectLongTasks(list.getEntries()))
longTaskObserver.observe({ type: 'longtask', buffered: false })
const inputProbe = document.querySelector('#input-probe')
inputProbe.addEventListener('click', () => {
  inputProbe.setAttribute('aria-pressed', inputProbe.getAttribute('aria-pressed') !== 'true' ? 'true' : 'false')
  if (inputActive) metrics.handledClicks++
})
const eventTimingSupported = PerformanceObserver.supportedEntryTypes.includes('event')
const collectEvents = entries => { if (inputActive) for (const entry of entries) if (entry.target?.id === 'input-probe' && entry.interactionId) metrics.inputEvents.push({ name: entry.name, interactionId: entry.interactionId, startTime: entry.startTime, duration: entry.duration, processingDelay: entry.processingStart-entry.startTime, processingDuration: entry.processingEnd-entry.processingStart }) }
const eventObserver = eventTimingSupported ? new PerformanceObserver(list => collectEvents(list.getEntries())) : null
eventObserver?.observe({ type: 'event', buffered: false, durationThreshold: 16 })

window.bench = {
  async auditFormat() { return auditFormat(blob) },
  async preload(project, config) {
    globalThis.__cpuConfig = config
    const start = performance.now(); blob = await (await actualFetch(`/fixture/${project}`)).blob()
    viewer = new Viewer({ canvasElement: document.querySelector('canvas'), transparent: true, backgroundColor: [.976,.977,.973], antialias: true, readableGeometryEnabled: true, preserveDrawingBuffer: true, saoEnabled: false, dtxEnabled: false })
    viewer.camera.up = [0,1,0]; loading = new ModelLoading(viewer)
    await frames(3)
    return { blobBytes: blob.size, excludedFetchMs: performance.now() - start }
  },
  async run(project) {
    metrics = { phases: {}, gpu: { calls: 0, allocatedBytes: 0, submittedBytes: 0 }, waitMs: 0, yields: 0, frameGaps: [], heartbeatGaps: [], longTasks: [], inputEvents: [], handledClicks: 0 }; observedLongTasks.length = 0
    lastFrame = lastHeartbeat = performance.now(); const start = performance.now(); measuring = true; inputActive = true
    const source = { id: project, artifactUrl: '/memory-artifact', manifest: { format: 'mesh-json', objects: [], indexGenerationId: 'cpu-experiment' } }
    loading.select([source]); current = await loading.get(source)
    const loadMs = performance.now() - start, loadingHeartbeat = gapSummary([...metrics.heartbeatGaps, performance.now()-lastHeartbeat]), publishStart = performance.now()
    loading.commit(new Map([[project, current]]))
    current.model.culled = false; current.model.visible = true; current.model.pickable = true
    const bounds = Array.from(current.model.aabb), center = bounds.slice(0,3).map((v,i) => (v+bounds[i+3])/2)
    const size = Math.max(...bounds.slice(0,3).map((v,i) => bounds[i+3]-v))
    viewer.camera.look = center; viewer.camera.eye = [center[0]+size,center[1]+size*.8,center[2]+size]
    await frames(3); const readyAt = performance.now(), readyMs = readyAt - start; measuring = false
    await frames(1); collectLongTasks(longTaskObserver.takeRecords())
    metrics.longTasks = observedLongTasks.filter(task => task.startMs < readyAt && task.startMs+task.durationMs > start)
    let vertices = 0, triangles = 0, maxObjectVertices = 0, retainedGeometryBytes = 0
    for (const object of current.objects.values()) { vertices += object.positions.length/3; triangles += object.indices.length/3; maxObjectVertices = Math.max(maxObjectVertices, object.positions.length/3); retainedGeometryBytes += object.positions.byteLength + object.indices.byteLength }
    return { loadMs, readyMs, loadStartMs: start, publishStartMs: publishStart, publishAndFramesMs: readyMs-(publishStart-start), phases: metrics.phases, gpuSubmission: metrics.gpu, waitMs: metrics.waitMs, yields: metrics.yields, loadingHeartbeat, heartbeat: gapSummary(metrics.heartbeatGaps), frames: gapSummary(metrics.frameGaps), longTasks: metrics.longTasks, objects: current.objects.size, vertices, triangles, maxObjectVertices, retainedGeometryBytes, bounds, layers: current.model.layerList.length }
  },
  async finishInput() {
    await frames(3); collectEvents(eventObserver?.takeRecords() ?? []); inputActive = false
    const interactions = new Map()
    for (const event of metrics.inputEvents) {
      const row = interactions.get(event.interactionId) ?? { interactionId: event.interactionId, duration: 0, processingDelay: 0 }
      row.duration = Math.max(row.duration,event.duration); row.processingDelay = Math.max(row.processingDelay,event.processingDelay); interactions.set(event.interactionId,row)
    }
    const rows = [...interactions.values()], duration = rows.map(r=>r.duration), delay = rows.map(r=>r.processingDelay)
    return { eventTimingSupported, handledClicks: metrics.handledClicks, observedInteractions: rows.length, thresholdMs: 16, durationP95ObservedMs: quantile(duration,.95), durationMaxMs: Math.max(0,...duration), processingDelayP95ObservedMs: quantile(delay,.95), processingDelayMaxMs: Math.max(0,...delay), interactions: rows, events: metrics.inputEvents, limitation: 'Event Timing omits durations below 16ms (quantized to 8ms). Observed-only p95 is censored, not all-input p95. Counts may also omit entries awaiting presentation. CDP injector attempts every 50ms with at most one pending click.' }
  },
  async orbit(ms = 2000) {
    const eye = Array.from(viewer.camera.eye), look = Array.from(viewer.camera.look)
    const gaps = []; let previous = performance.now(), start = previous
    while (performance.now()-start < ms) { await frames(1); const now = performance.now(); viewer.camera.orbitYaw((now-previous)*.036); gaps.push(now-previous); previous = now }
    viewer.camera.eye = eye; viewer.camera.look = look; await frames(3)
    return gapSummary(gaps)
  },
  pick() {
    const canvas = document.querySelector('canvas')
    for (let y = .25; y <= .75; y += .01) for (let x = .25; x <= .75; x += .01) {
      const hit = viewer.scene.pick({ canvasPos: [canvas.clientWidth*x,canvas.clientHeight*y], pickSurface: true })
      if (hit?.entity) return { id: hit.entity.id, worldPos: Array.from(hit.worldPos ?? []) }
    }
    return null
  },
}
