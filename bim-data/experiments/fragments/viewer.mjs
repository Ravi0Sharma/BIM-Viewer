import * as THREE from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { FragmentsModels } from '@thatopen/fragments'
import workerUrl from '@thatopen/fragments/worker?url'

const canvas = document.querySelector('canvas')
const status = document.querySelector('#status')
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true })
renderer.setPixelRatio(1)
const scene = new THREE.Scene()
scene.background = new THREE.Color('#e9eef2')
scene.add(new THREE.HemisphereLight(0xffffff, 0x607080, 2))
const sun = new THREE.DirectionalLight(0xffffff, 2)
sun.position.set(100, 200, 80)
scene.add(sun)
const camera = new THREE.PerspectiveCamera(45, 1, 0.1, 100000)
camera.position.set(100, 80, 100)
const controls = new OrbitControls(camera, canvas)
const fragments = new FragmentsModels(workerUrl)
fragments.settings.graphicsQuality = 1
fragments.settings.autoCoordinate = false
const errors = []
controls.addEventListener('change', () => { void fragments.update().catch(e => errors.push(e.message)) })
function resize() {
  renderer.setSize(innerWidth, innerHeight)
  camera.aspect = innerWidth / innerHeight
  camera.updateProjectionMatrix()
}
resize()
addEventListener('resize', resize)
const frames = []
let lastFrame = performance.now(), lastBeat = lastFrame, maxBeatGap = 0
setInterval(() => {
  const now = performance.now()
  maxBeatGap = Math.max(maxBeatGap, now - lastBeat)
  lastBeat = now
}, 100)
renderer.setAnimationLoop(now => {
  frames.push(now - lastFrame)
  if (frames.length > 2000) frames.shift()
  lastFrame = now
  renderer.render(scene, camera)
})
let pending = null
const models = () => [...fragments.models.list.values()].filter(m => !m.frozen)
const summary = () => ({
  ids: models().map(m => m.modelId),
  registryIds: [...fragments.models.list.keys()],
  tiles: models().map(m => ({ id: m.modelId, count: m.tiles.size, residentItems: m.visibleItems.size })),
  renderer: { geometries: renderer.info.memory.geometries, textures: renderer.info.memory.textures, calls: renderer.info.render.calls, triangles: renderer.info.render.triangles },
  maxHeartbeatGapMs: maxBeatGap,
  errors,
})
function show(message = '') {
  status.textContent = `${message}\n${models().length} modeller · ${renderer.info.memory.geometries} GPU-geometrier`
}
function fit() {
  const box = new THREE.Box3()
  for (const model of models()) {
    model.object.updateMatrixWorld(true)
    box.union(model.box)
  }
  if (box.isEmpty()) return
  const center = box.getCenter(new THREE.Vector3())
  const radius = box.getSize(new THREE.Vector3()).length() / 2
  controls.target.copy(center)
  camera.position.copy(center).add(new THREE.Vector3(1, 0.7, 1).normalize().multiplyScalar(radius / Math.sin(Math.PI / 8) * 1.1))
  camera.near = Math.max(0.01, radius / 10000)
  camera.far = Math.max(1000, radius * 30)
  camera.updateProjectionMatrix()
  controls.update()
}
async function load(id, { fitView = true } = {}) {
  if (!/^(digital_hub|sixty5)-(arc|plumbing|ventilation|heating)$/.test(id)) throw new Error('Unknown experiment model')
  if (pending) throw new Error('Wait for current load')
  if (fragments.models.list.has(id)) throw new Error('Model already loaded')
  const task = { id, controller: new AbortController(), phase: 'fetch', cancelled: false }
  pending = task
  const start = performance.now()
  try {
    show(`Hämtar ${id}`)
    const response = await fetch(`/${id}.frag`, { signal: task.controller.signal })
    if (!response.ok) throw new Error(`HTTP ${response.status}`)
    const buffer = await response.arrayBuffer()
    const bytes = buffer.byteLength
    const fetched = performance.now()
    task.phase = 'worker'
    show(`Öppnar ${id}`)
    const model = await fragments.load(buffer, { modelId: id, camera })
    task.phase = 'finishing'
    task.controller.signal.throwIfAborted()
    // Disable automatic per-model recentering. Recover the original IFC world
    // translation explicitly; verification reports expose any coordinate mismatch.
    const coordinates = await model.getCoordinates()
    task.controller.signal.throwIfAborted()
    const recovery = (await model.getCoordinationMatrix()).clone().invert()
    task.controller.signal.throwIfAborted()
    model.object.matrixAutoUpdate = false
    model.object.matrix.copy(recovery)
    scene.add(model.object)
    model.object.updateMatrixWorld(true)
    const loaded = performance.now()
    if (fitView) fit()
    await fragments.update(true)
    task.controller.signal.throwIfAborted()
    await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))
    task.controller.signal.throwIfAborted()
    const ready = performance.now()
    const geometryIds = await model.getItemsIdsWithGeometry()
    task.controller.signal.throwIfAborted()
    show(`${id}: ${geometryIds.length} geometriska objekt · ${((ready - start) / 1000).toFixed(2)} s`)
    return { id, bytes, fetchMs: fetched - start, setupMs: loaded - fetched, readyMs: ready - start, geometryCount: geometryIds.length, coordinates, box: [...model.box.min, ...model.box.max], ...summary() }
  } catch (error) {
    const model = fragments.models.list.get(id)
    if (model) scene.remove(model.object)
    await fragments.disposeModel(id)
    throw error
  } finally { if (pending === task) pending = null }
}
async function remove(id) {
  const model = fragments.models.list.get(id)
  if (model) scene.remove(model.object)
  await fragments.disposeModel(id)
  await fragments.update(true)
  show()
  return summary()
}
async function clear() {
  if (pending) throw new Error('Cancel and await load before clearing')
  for (const id of [...fragments.models.list.keys()]) await remove(id)
  return summary()
}
function cancel() {
  if (!pending) return { cancelled: false }
  pending.cancelled = true
  pending.controller.abort()
  if (pending.phase === 'worker') fragments.abort(pending.id)
  show('Avbryter…')
  return { cancelled: true, phase: pending.phase, id: pending.id }
}
async function inspect(id, expected) {
  const model = fragments.models.list.get(id)
  model.object.updateMatrixWorld(true)
  const geometryIds = await model.getItemsIdsWithGeometry()
  const guids = await model.getGuidsByLocalIds(geometryIds)
  const samples = []
  for (const item of expected.samples) {
    const [localId] = await model.getLocalIdsByGuids([item.guid])
    if (localId == null) { samples.push({ guid: item.guid, missing: true }); continue }
    const geometries = await model.getItemsGeometry([localId], 0)
    const box = new THREE.Box3()
    let vertices = 0, triangles = 0
    for (const group of geometries) for (const mesh of group) {
      const matrix = new THREE.Matrix4().fromArray(mesh.transform.elements)
      matrix.premultiply(model.object.matrixWorld)
      for (let i = 0; i < (mesh.positions?.length || 0); i += 3) {
        box.expandByPoint(new THREE.Vector3(mesh.positions[i], mesh.positions[i + 1], mesh.positions[i + 2]).applyMatrix4(matrix))
        vertices++
      }
      triangles += (mesh.indices?.length || 0) / 3
    }
    samples.push({ guid: item.guid, localId, bounds: box.isEmpty() ? null : [...box.min, ...box.max], vertices, triangles })
  }
  return { key: expected.key, id, guids, geometryCount: geometryIds.length, samples }
}
async function orbit(ms = 5000) {
  const times = [], radius = camera.position.distanceTo(controls.target)
  const initial = camera.position.clone(), target = controls.target.clone()
  const start = performance.now()
  let last = start
  await new Promise(resolve => {
    function tick(now) {
      times.push(now - last); last = now
      const angle = (now - start) / ms * Math.PI * 2
      camera.position.copy(target).add(new THREE.Vector3(Math.cos(angle) * radius * 0.8, radius * 0.6, Math.sin(angle) * radius * 0.8))
      controls.update()
      if (now - start < ms) requestAnimationFrame(tick); else resolve()
    }
    requestAnimationFrame(tick)
  })
  camera.position.copy(initial); controls.update()
  await fragments.update(true)
  times.sort((a,b) => a-b)
  return { elapsedMs: performance.now() - start, frames: times.length, fps: times.length / (times.reduce((a,b) => a+b,0) / 1000), p95FrameMs: times[Math.floor(times.length * 0.95)], maxFrameMs: Math.max(...times), ...summary() }
}
async function pick() {
  const rect = canvas.getBoundingClientRect()
  for (const x of [0, -0.2, 0.2]) for (const y of [0, -0.2, 0.2]) {
    const mouse = new THREE.Vector2(rect.left + (x + 1) * rect.width / 2, rect.top + (1 - y) * rect.height / 2)
    const hits = []
    for (const model of models()) {
      const result = await model.raycast({ camera, mouse, dom: canvas })
      if (result) hits.push({ model, result })
    }
    hits.sort((a,b) => a.result.distance - b.result.distance)
    if (hits.length) {
      const {model,result} = hits[0]
      return { modelId: model.modelId, localId: result.localId, guid: (await model.getGuidsByLocalIds([result.localId]))[0], point: result.point.toArray(), distance: result.distance }
    }
  }
  return null
}
async function section(id, sample, wholeModel = false) {
  const model = fragments.models.list.get(id)
  model.object.updateMatrixWorld(true)
  const [localId] = await model.getLocalIdsByGuids([sample.guid])
  if (localId == null) throw new Error('Section sample GUID missing')
  const height = (sample.bounds[1] + sample.bounds[4]) / 2
  const worldPlane = new THREE.Plane(new THREE.Vector3(0,1,0), -height)
  const localPlane = worldPlane.clone().applyMatrix4(model.object.matrixWorld.clone().invert())
  const start = performance.now()
  const result = await model.getSection(localPlane, wholeModel ? undefined : [localId])
  if (!result.index || result.index % 2 || result.index * 3 > result.buffer.length || result.fillsIndices.some(i => i < 0 || i >= result.index)) throw new Error('Invalid section buffer')
  const points = [], box = new THREE.Box3()
  let maxPlaneErrorMetres = 0
  for (let i=0;i<result.index;i++) {
    const point = new THREE.Vector3().fromArray(result.buffer,i*3).applyMatrix4(model.object.matrixWorld)
    if (!point.toArray().every(Number.isFinite)) throw new Error('Non-finite section')
    points.push(point); box.expandByPoint(point)
    maxPlaneErrorMetres = Math.max(maxPlaneErrorMetres, Math.abs(worldPlane.distanceToPoint(point)))
  }
  const width = Math.max(0.01,box.max.x-box.min.x), depth = Math.max(0.01,box.max.z-box.min.z)
  const pad = Math.max(width,depth)*0.05
  const paths=[]
  for(let i=0;i<points.length;i+=2) paths.push(`M${points[i].x-box.min.x},${points[i].z-box.min.z} L${points[i+1].x-box.min.x},${points[i+1].z-box.min.z}`)
  const svg=`<svg xmlns="http://www.w3.org/2000/svg" viewBox="${-pad} ${-pad} ${width+2*pad} ${depth+2*pad}" width="1200" height="600"><title>Fragments: verifierat objektsnitt</title><rect x="${-pad}" y="${-pad}" width="${width+2*pad}" height="${depth+2*pad}" fill="white"/><path d="${paths.join(' ')}" fill="none" stroke="#173649" stroke-width="${Math.max(width,depth)/500}"/></svg>`
  return { id, guid:sample.guid, localId, wholeModel, elapsedMs:performance.now()-start, segmentCount:result.index/2, fillTriangleCount:result.fillsIndices.length/3, maxPlaneErrorMetres, worldOrigin:[box.min.x,height,box.min.z], projection:'SVG(x,z) in metres relative to worldOrigin; section lines only, no dimensions, symbols or production drawing validation', svg }
}
window.bench = { load, remove, clear, cancel, inspect, orbit, pick, section, summary, pending: () => pending ? { id: pending.id, phase: pending.phase } : null, resetHeartbeat: () => { maxBeatGap = 0; lastBeat = performance.now() }, settings: { graphicsQuality: 1, autoCoordinate: false, maxWorkers: fragments.maxWorkers, shadows: false, edges: 'Fragments material defaults', pixelRatio: 1 } }
const run = async operation => { try { await operation() } catch (error) { show(error.message) } }
document.querySelector('#load').onclick = () => run(() => load(document.querySelector('#model').value))
document.querySelector('#clear').onclick = () => run(clear)
document.querySelector('#cancel').onclick = cancel
show('Redo. Original och vanlig app är oförändrade.')
