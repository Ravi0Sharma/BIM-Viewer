import { useEffect, useMemo, useRef, useState } from 'react'
import { AnnotationsPlugin, SectionPlane, SceneModel, Viewer, XKTLoaderPlugin, math } from '@xeokit/xeokit-sdk'
import { Box, Eye, EyeOff, Home, Layers3, Maximize, MessageSquareText, Move3D, RotateCcw, Scissors, UserRound } from 'lucide-react'
import type { ModelManifest, ModelObject, ModelSource, ModelViewportProps, Point3 } from './types'
import { intersectTriangles } from './picking'
import { ModelNotes } from './ModelNotes'
import { issueStatusLabel } from '../types'
import './viewports.css'

type Loaded = { source: ModelSource; manifest: ModelManifest; model: SceneModel; objects: Map<string, ModelObject> }
const sourceIdentity = (source: ModelSource) => `${source.id}:${source.manifestUrl ?? ''}:${source.artifactUrl ?? ''}:${source.manifest?.indexGenerationId ?? ''}`
const sourceGeneration = (entry: Loaded | undefined) => entry?.manifest.indexGenerationId ?? (entry?.source.manifestUrl ? new URL(entry.source.manifestUrl, window.location.href).searchParams.get('generationId') ?? undefined : undefined)
const escape = (value: string) => value.replace(/[&<>"']/g, char => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[char]!)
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
function validBounds(bounds: number[]) { return bounds.length === 6 && bounds.every(Number.isFinite) && bounds[3] >= bounds[0] }

export function ModelViewport(props: ModelViewportProps) {
  const canvas = useRef<HTMLCanvasElement>(null)
  const container = useRef<HTMLDivElement>(null)
  const loaded = useRef(new Map<string, Loaded>())
  const entityLookup = useRef(new Map<string, { versionId: string; object: ModelObject }>())
  const section = useRef<SectionPlane | null>(null)
  const plugin = useRef<AnnotationsPlugin | null>(null)
  const callbacks = useRef(props); callbacks.current = props
  const pointerStart = useRef<[number, number] | null>(null)
  const [engine, setEngine] = useState<Viewer | null>(null)
  const [recovery, setRecovery] = useState(0)
  const [generation, setGeneration] = useState(0)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [selected, setSelected] = useState<{ entityId: string; object: ModelObject; versionId: string; point: Point3 } | null>(null)
  const [firstPerson, setFirstPerson] = useState(false)
  const [clip, setClip] = useState(false)
  const [clipAxis, setClipAxis] = useState<'x' | 'y' | 'z'>('y')
  const [clipRatio, setClipRatio] = useState(.5)
  const [showObjects, setShowObjects] = useState(false)
  const [showNotes, setShowNotes] = useState(false)
  const [noteDiscipline, setNoteDiscipline] = useState('')
  const [noteStatus, setNoteStatus] = useState('')
  const [search, setSearch] = useState('')
  const [hidden, setHidden] = useState<Set<string>>(new Set())
  const [localLevel, setLocalLevel] = useState('')
  const [hasFocus, setHasFocus] = useState(false)
  const [objectCount, setObjectCount] = useState(0)
  const sourceKey = props.models.map(sourceIdentity).join('|')
  const levels = [...new Map([...loaded.current.values()].flatMap(entry => entry.manifest.levels ?? []).map(level => [level.id, level])).values()]
  const externalLevelMatches = !!props.levelId && levels.some(level => level.id === props.levelId)
  const activeLevel = externalLevelMatches ? props.levelId : localLevel
  const disciplines = [...new Set(props.models.map(model => model.discipline || 'Ej angiven'))].sort()
  const availableNotes = useMemo(() => (props.issues ?? []).flatMap(issue => {
    const entry = loaded.current.get(issue.location.modelVersionId)
    if (!entry) return []
    if (issue.location.indexGenerationId && sourceGeneration(entry) !== issue.location.indexGenerationId) return []
    const match = [...entry.objects.entries()].find(([, object]) => object.id === issue.location.objectId)
    if (match && hidden.has(match[0])) return []
    const object = match?.[1]
    const level = entry.manifest.levels?.find(item => item.id === object?.levelId)
    const discipline = entry.source.discipline || 'Ej angiven'
    return [{ ...issue, level, discipline, context: [level?.name, discipline].filter(Boolean).join(' · ') }]
  }), [engine, props.issues, generation, hidden])
  const visibleNotes = useMemo(() => {
    const targetLevel = [...loaded.current.values()].flatMap(entry => entry.manifest.levels ?? []).find(level => level.id === activeLevel)
    return availableNotes.filter(note => {
      // Floor identity comes from the anchored object, never a guessed height.
      const sameLevel = note.level?.id === activeLevel || (targetLevel?.elevation !== undefined && note.level?.elevation !== undefined && Math.abs(targetLevel.elevation - note.level.elevation) < .05)
      return (!activeLevel || sameLevel) && (!showNotes || ((!noteDiscipline || note.discipline === noteDiscipline) && (!noteStatus || note.status === noteStatus)))
    })
  }, [availableNotes, activeLevel, showNotes, noteDiscipline, noteStatus])

  useEffect(() => {
    if (!canvas.current || !container.current) return
    let viewer: Viewer
    try {
      viewer = new Viewer({ canvasElement: canvas.current, keyboardEventsElement: canvas.current,
        transparent: true, backgroundColor: [.976, .977, .973], antialias: true,
        readableGeometryEnabled: true, preserveDrawingBuffer: true, saoEnabled: false, dtxEnabled: false })
      viewer.scene.input.setKeyboardEnabled(false)
      viewer.cameraControl.keyboardEnabledOnlyIfMouseover = false
      viewer.cameraControl.navMode = 'orbit'
      viewer.camera.up = [0, 1, 0]
      viewer.scene.selectedMaterial.fillAlpha = .18
      plugin.current = new AnnotationsPlugin(viewer, { container: container.current })
      plugin.current.on('markerClicked', annotation => callbacks.current.onIssueSelect?.(annotation.id))
      loaded.current.clear(); entityLookup.current.clear(); callbacks.current.onLoadedVersionsChange?.([]); setEngine(viewer); setError(null)
    } catch (cause) { setError(`3D-visningen kunde inte starta. ${(cause as Error).message}`); return }
    const target = canvas.current
    const lost = (event: Event) => { event.preventDefault(); callbacks.current.onLoadedVersionsChange?.([]); setError('Grafiken avbröts. Starta om 3D-visningen; övrigt arbete finns kvar.') }
    const restored = () => { setEngine(null); setRecovery(value => value + 1) }
    target.addEventListener('webglcontextlost', lost); target.addEventListener('webglcontextrestored', restored)
    const resize = new ResizeObserver(() => { viewer.scene.render(true) })
    resize.observe(container.current)
    return () => { resize.disconnect(); target.removeEventListener('webglcontextlost', lost); target.removeEventListener('webglcontextrestored', restored); plugin.current = null; section.current = null; loaded.current.clear(); entityLookup.current.clear(); viewer.destroy(); callbacks.current.onLoadedVersionsChange?.([]) }
  }, [recovery])

  useEffect(() => {
    if (!engine) return
    const abort = new AbortController(); let cancelled = false; let committed = false; const staged: Loaded[] = []
    setLoading(true); setError(null)
    const load = async () => {
      try {
        const next = new Map<string, Loaded>()
        for (const source of props.models) {
          if (cancelled) return
          const previous = loaded.current.get(source.id)
          if (previous && sourceIdentity(previous.source) === sourceIdentity(source)) { next.set(source.id, previous); continue }
          const manifest = source.manifest ?? await (await fetchFile(source.manifestUrl ?? `/api/v1/model-versions/${source.id}/manifest`, abort.signal)).json() as ModelManifest
          const url = source.artifactUrl ?? manifest.artifactUrl ?? `/api/v1/model-versions/${source.id}/artifact`
          const generationId = manifest.indexGenerationId ?? (source.manifestUrl ? new URL(source.manifestUrl, window.location.href).searchParams.get('generationId') : null)
          if (previous && generationId && sourceGeneration(previous) === generationId) { next.set(source.id, { ...previous, source }); continue }
          const sceneId = source.id + (generationId ? `:${encodeURIComponent(generationId)}` : '')
          let model: SceneModel
          const objectMap = new Map<string, ModelObject>()
          if (manifest.format === 'mesh-json') {
            const artifact = await (await fetchFile(url, abort.signal)).json() as ModelManifest
            if (cancelled) return
            if (artifact.format !== 'mesh-json' || !artifact.objects?.length) throw new Error('Modellen saknar läsbar 3D-geometri.')
            model = new SceneModel(engine.scene, { id: `model:${sceneId}`, isModel: true, visible: false, edges: true, dtxEnabled: false })
            const entry: Loaded = { source, manifest, model, objects: objectMap }; staged.push(entry)
            for (const [index, object] of artifact.objects.entries()) {
              if (!object.positions?.length || !object.indices?.length) continue
              const meshId = `mesh:${sceneId}:${index}`; const entityId = `object:${sceneId}:${object.id}`
              // RTC retains common engineering coordinates while sending small
              // vertex offsets to WebGL. It does not alter persisted locations.
              const origin = [0, 1, 2].map(axis => object.positions![axis])
              const positions = object.positions.map((value, i) => value - origin[i % 3])
              const config = { id: meshId, primitive: 'triangles', positions, indices: object.indices,
                normals: object.normals ?? [], origin, color: object.color ?? [.75, .78, .79], opacity: object.opacity ?? 1 }
              // SDK declarations mark unused compressed attributes as required.
              const accepted = model.createMesh(config as Parameters<SceneModel['createMesh']>[0])
              if (!accepted) throw new Error(`Kunde inte skapa geometri för ${object.name}.`)
              model.createEntity({ id: entityId, meshIds: [meshId], isObject: true, edges: true })
              objectMap.set(entityId, object)
            }
            model.finalize()
            next.set(source.id, entry)
          } else if (manifest.format === 'xkt') {
            const bytes = await (await fetchFile(url, abort.signal)).arrayBuffer()
            if (cancelled) return
            const loader = new XKTLoaderPlugin(engine, { id: `xkt:${source.id}` })
            model = loader.load({ id: `model:${sceneId}`, xkt: bytes, globalizeObjectIds: true, edges: true, dtxEnabled: false })
            model.visible = false
            const entry: Loaded = { source, manifest, model, objects: objectMap }; staged.push(entry)
            await new Promise<void>((resolve, reject) => { model.on('loaded', () => resolve()); model.on('error', message => reject(new Error(message))); abort.signal.addEventListener('abort', () => reject(new DOMException('Aborted', 'AbortError')), { once: true }) })
            for (const [id, entity] of Object.entries(model.objects)) {
              const originalId = entity.originalSystemId || id
              objectMap.set(id, manifest.objects.find(object => object.id === originalId) ?? { id: originalId, name: originalId, type: 'Objekt' })
            }
            next.set(source.id, entry)
          } else throw new Error('Modellformatet stöds inte av denna visare.')
        }
        if (cancelled) { staged.splice(0).forEach(entry => entry.model.destroy()); return }
        // Commit the complete replacement only after every requested file loads.
        for (const [id, old] of loaded.current) if (next.get(id)?.model !== old.model) old.model.destroy()
        loaded.current = next; committed = true; entityLookup.current.clear()
        for (const [versionId, entry] of next) { entry.model.visible = true; for (const [id, object] of entry.objects) entityLookup.current.set(id, { versionId, object }) }
        section.current?.destroy(); section.current = null; setClip(false); setHidden(new Set()); setSelected(null); setLocalLevel(''); callbacks.current.onObjectSelected?.(null)
        setObjectCount(entityLookup.current.size); setGeneration(value => value + 1)
        callbacks.current.onLoadedVersionsChange?.([...next.keys()])
        if (next.size && validBounds(Array.from(engine.scene.aabb))) {
          const bounds = Array.from(engine.scene.aabb); const center = [0, 1, 2].map(axis => (bounds[axis] + bounds[axis + 3]) / 2)
          const size = Math.max(bounds[3] - bounds[0], bounds[4] - bounds[1], bounds[5] - bounds[2], 1)
          engine.camera.eye = [center[0] + size, center[1] + size * .8, center[2] + size]
          engine.camera.look = center; engine.camera.up = [0, 1, 0]
          engine.cameraFlight.jumpTo({ aabb: bounds, fit: true })
        }
      } catch (cause) {
        staged.splice(0).forEach(entry => { if (loaded.current.get(entry.source.id)?.model !== entry.model) entry.model.destroy() })
        if (!cancelled) setError(`Kunde inte läsa modellvyn. ${(cause as Error).message} Föregående fungerande vy behålls.`)
      } finally { if (cancelled && !committed) staged.splice(0).forEach(entry => entry.model.destroy()); if (!cancelled) setLoading(false) }
    }
    void load()
    return () => { cancelled = true; abort.abort() }
  }, [engine, sourceKey])

  useEffect(() => {
    if (!engine) return
    const targetLevel = levels.find(level => level.id === activeLevel)
    for (const [id, { object, versionId }] of entityLookup.current) {
      const entity = engine.scene.objects[id]
      const ownLevel = loaded.current.get(versionId)?.manifest.levels?.find(level => level.id === object.levelId)
      const sameElevation = targetLevel?.elevation !== undefined && ownLevel?.elevation !== undefined && Math.abs(targetLevel.elevation - ownLevel.elevation) < .05
      if (entity) entity.visible = !hidden.has(id) && (!activeLevel || !object.levelId || object.levelId === activeLevel || sameElevation)
    }
  }, [engine, generation, hidden, activeLevel])
  useEffect(() => {
    if (!engine) return
    engine.cameraControl.navMode = firstPerson ? 'firstPerson' : 'orbit'
    engine.cameraControl.followPointer = !firstPerson
  }, [engine, firstPerson])
  useEffect(() => {
    if (!engine) return
    if (!clip) { section.current?.destroy(); section.current = null; return }
    const bounds = Array.from(engine.scene.aabb); if (!validBounds(bounds)) return
    const axis = { x: 0, y: 1, z: 2 }[clipAxis]; const position = [0, 1, 2].map(index => (bounds[index] + bounds[index + 3]) / 2)
    position[axis] = bounds[axis] + (bounds[axis + 3] - bounds[axis]) * clipRatio
    const direction = [0, 0, 0]; direction[axis] = -1
    if (!section.current) section.current = new SectionPlane(engine.scene, { pos: position, dir: direction })
    else { section.current.pos = position; section.current.dir = direction }
  }, [engine, clip, clipAxis, clipRatio, generation])
  useEffect(() => {
    const annotations = plugin.current; if (!annotations || !engine) return
    annotations.clear()
    for (const [index, issue] of visibleNotes.entries()) {
      annotations.createAnnotation({ id: issue.id, worldPos: issue.location.point, occludable: false,
        markerHTML: `<button type="button" class="wb-model-pin${props.selectedIssueId === issue.id ? ' selected' : ''}" aria-label="${escape(issue.title)}" title="${escape(issue.title)}">${showNotes ? index + 1 : '!'}</button>`,
        markerShown: true, labelShown: false })
    }
  }, [engine, generation, visibleNotes, props.selectedIssueId, showNotes])
  useEffect(() => {
    const location = props.restoreLocation
    if (!engine || !location || !loaded.current.has(location.modelVersionId)) return
    if (location.indexGenerationId && sourceGeneration(loaded.current.get(location.modelVersionId)) !== location.indexGenerationId) return
    const required = location.visibleModelVersionIds ?? [location.modelVersionId]
    if (required.some(id => !loaded.current.has(id))) { setError('Den sparade vyn kräver andra modellrevisioner. Visa dessa för att återställa platsen.'); return }
    if (location.camera) { engine.camera.eye = [...location.camera.eye]; engine.camera.look = [...location.camera.look]; engine.camera.up = [...location.camera.up] }
    if (location.filters) {
      setHidden(new Set((location.filters.hiddenObjectIds ?? []).filter(id => entityLookup.current.has(id))))
      setLocalLevel(location.filters.levelId ?? '')
      const projection = location.filters.projection
      if (projection === 'perspective' || projection === 'ortho') engine.camera.projection = projection
      const savedPlane = location.filters.sectionPlanes?.[0]
      if (savedPlane) {
        const axis = savedPlane.dir.findIndex(value => Math.abs(value) > .5)
        const bounds = Array.from(engine.scene.aabb)
        if (axis >= 0 && validBounds(bounds)) { setClipAxis((['x', 'y', 'z'] as const)[axis]); setClipRatio((savedPlane.pos[axis] - bounds[axis]) / (bounds[axis + 3] - bounds[axis] || 1)); setClip(true) }
      } else setClip(false)
    }
    if (location.objectId) {
      const match = [...entityLookup.current.entries()].find(([, value]) => value.versionId === location.modelVersionId && value.object.id === location.objectId)
      if (match) {
        setHidden(previous => { const next = new Set(previous); next.delete(match[0]); return next })
        engine.scene.setObjectsSelected(engine.scene.selectedObjectIds, false); engine.scene.setObjectsSelected([match[0]], true)
        setSelected({ entityId: match[0], object: match[1].object, versionId: location.modelVersionId, point: location.point })
        if (!location.camera) engine.cameraFlight.flyTo({ aabb: Array.from(engine.scene.objects[match[0]].aabb), duration: .5 })
      }
    } else {
      engine.scene.setObjectsSelected(engine.scene.selectedObjectIds, false); setSelected(null)
      const bounds = Array.from(engine.scene.aabb)
      if (!location.camera && validBounds(bounds)) engine.cameraFlight.flyTo({ aabb: bounds, fit: true, duration: .5 })
    }
  }, [engine, generation, props.restoreLocation])

  function selectPoint(event: React.PointerEvent<HTMLCanvasElement>) {
    if (!engine || event.button !== 0) return
    event.currentTarget.focus()
    const rect = event.currentTarget.getBoundingClientRect()
    const canvasPosition = [event.clientX - rect.left, event.clientY - rect.top]
    const result = engine.scene.pick({ canvasPos: canvasPosition, pickSurface: true, pickSurfacePrecision: true })
    if (!result?.entity || !result.worldPos) return
    const entityId = String(result.entity.id)
    const info = entityLookup.current.get(entityId); if (!info) return
    callbacks.current.onObjectSelected?.({ versionId: info.versionId, objectId: info.object.id, indexGenerationId: sourceGeneration(loaded.current.get(info.versionId)), name: info.object.name })
    const geometry = info.object.positions && info.object.indices ? { positions: info.object.positions, indices: info.object.indices } : loaded.current.get(info.versionId)?.model.objects[entityId]?.getGeometryData()
    if (!geometry) return
    const rayOrigin = [0, 0, 0]; const rayDirection = [0, 0, 0]
    // This public SDK math helper is missing from this version's .d.ts.
    const rayMath = math as typeof math & { canvasPosToWorldRay: (canvas: HTMLCanvasElement, view: number[], projection: number[], mode: string, position: number[], origin: number[], direction: number[]) => void }
    rayMath.canvasPosToWorldRay(event.currentTarget, engine.camera.viewMatrix, engine.camera.projMatrix, engine.camera.projection, canvasPosition, rayOrigin, rayDirection)
    const point = intersectTriangles(geometry.positions, geometry.indices, rayOrigin, rayDirection, section.current ? [{ pos: Array.from(section.current.pos), dir: Array.from(section.current.dir) }] : [])
    if (!point) { setError('Ingen exakt yta kunde träffas. Välj en punkt längre från objektets kant.'); return }
    setError(null)
    engine.scene.setObjectsSelected(engine.scene.selectedObjectIds, false); engine.scene.setObjectsSelected([entityId], true)
    setSelected({ entityId, object: info.object, versionId: info.versionId, point })
    const location = { kind: 'model' as const, modelVersionId: info.versionId, objectId: info.object.id, indexGenerationId: sourceGeneration(loaded.current.get(info.versionId)), point,
      camera: { eye: Array.from(engine.camera.eye), look: Array.from(engine.camera.look), up: Array.from(engine.camera.up) },
      visibleModelVersionIds: [...loaded.current.keys()], filters: { levelId: activeLevel || '', hiddenObjectIds: [...hidden],
        sectionPlanes: section.current ? [{ pos: Array.from(section.current.pos), dir: Array.from(section.current.dir) }] : [], projection: engine.camera.projection } }
    let capture: File | undefined
    try {
      const width = Math.min(1280, event.currentTarget.clientWidth)
      const height = Math.max(1, Math.round(width * event.currentTarget.clientHeight / Math.max(1, event.currentTarget.clientWidth)))
      // Snapshot and camera are frozen in the same synchronous event. Encoding
      // a File from those bytes never reads a later camera or current canvas.
      const snapshot = engine.getSnapshot({ format: 'png', width, height })
      const binary = atob(snapshot.slice(snapshot.indexOf(',') + 1)); const bytes = new Uint8Array(binary.length)
      for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i)
      capture = new File([bytes], `platsbild-${Date.now()}.png`, { type: 'image/png' })
    } catch { setError('Platsen är vald, men platsbilden kunde inte skapas. Välj platsen igen för att försöka på nytt.') }
    callbacks.current.onLocationSelected?.(location, capture)
  }
  function reset() {
    if (!engine) return
    setHidden(new Set()); setClip(false); setSelected(null); setLocalLevel(''); callbacks.current.onObjectSelected?.(null)
    engine.scene.setObjectsSelected(engine.scene.selectedObjectIds, false)
    if (objectCount) engine.cameraFlight.jumpTo({ aabb: Array.from(engine.scene.aabb), fit: true })
  }
  function focusObject(entityId: string) {
    if (!engine) return
    const info = entityLookup.current.get(entityId); if (!info) return
    callbacks.current.onObjectSelected?.({ versionId: info.versionId, objectId: info.object.id, indexGenerationId: sourceGeneration(loaded.current.get(info.versionId)), name: info.object.name })
    const bounds = Array.from(engine.scene.objects[entityId].aabb)
    setSelected({ entityId, object: info.object, versionId: info.versionId, point: [0, 1, 2].map(axis => (bounds[axis] + bounds[axis + 3]) / 2) as Point3 })
    setHidden(previous => { const next = new Set(previous); next.delete(entityId); return next }); setLocalLevel('')
    engine.scene.setObjectsSelected(engine.scene.selectedObjectIds, false); engine.scene.setObjectsSelected([entityId], true)
    engine.cameraFlight.flyTo({ aabb: Array.from(engine.scene.objects[entityId].aabb), duration: .5 })
  }
  return <section className="wb-viewport wb-model" aria-label="3D-modell">
    <div className="wb-viewport-toolbar wb-model-tools" role="toolbar" aria-label="Modellverktyg"><button onClick={reset} title="Visa hela modellen"><Home size={15} />Översikt</button><button title="Anteckningar" aria-label="Anteckningar" aria-pressed={showNotes} className={showNotes ? 'active' : ''} onClick={() => setShowNotes(value => !value)}><MessageSquareText size={15} />Anteckningar</button><button title="Gå i modellen" aria-pressed={firstPerson} className={firstPerson ? 'active' : ''} onClick={() => setFirstPerson(value => !value)}><UserRound size={15} />Gå i modellen</button><button title="Snitt" aria-pressed={clip} className={clip ? 'active' : ''} onClick={() => setClip(value => !value)}><Scissors size={15} />Snitt</button><button title="Dölj valt objekt" disabled={!selected} onClick={() => { if (selected) { setHidden(previous => new Set(previous).add(selected.entityId)); setSelected(null) } }}><EyeOff size={15} />Dölj</button><button title="Visa dolda objekt" aria-label="Visa dolda objekt" disabled={!hidden.size} onClick={() => setHidden(new Set())}><Eye size={15} /></button><button title="Objekt" className={showObjects ? 'active' : ''} onClick={() => setShowObjects(value => !value)}><Layers3 size={15} />Objekt</button><span className="wb-toolbar-spacer" />{levels.length > 0 && <label className="wb-model-level"><span>Modellens våningsplan</span><select aria-label="Modellens våningsplan" value={activeLevel || ''} onChange={event => setLocalLevel(event.target.value)} disabled={externalLevelMatches}><option value="">Alla våningsplan</option>{levels.map(level => <option key={level.id} value={level.id}>{level.name}</option>)}</select></label>}<button aria-label="Helskärm" title="Helskärm" onClick={() => void container.current?.requestFullscreen?.()}><Maximize size={15} /></button></div>
    {clip && <div className="wb-tool-options"><span>Snittplan</span><select aria-label="Snittaxel" value={clipAxis} onChange={event => setClipAxis(event.target.value as 'x' | 'y' | 'z')}><option value="x">X</option><option value="y">Höjd</option><option value="z">Z</option></select><input aria-label="Snittposition" type="range" min="0" max="1" step=".005" value={clipRatio} onChange={event => setClipRatio(+event.target.value)} /></div>}
    {error && <div className="wb-viewport-error" role="alert">{error}<button onClick={() => { setEngine(null); setRecovery(value => value + 1) }}><RotateCcw size={13} />Starta om 3D</button></div>}
    <div className="wb-model-stage" ref={container}>
      <canvas key={recovery} ref={canvas} className="wb-model-canvas" tabIndex={0} aria-label="Interaktiv 3D-modell. Klicka för fokus och välj en plats." onPointerDown={event => { event.currentTarget.focus(); pointerStart.current = [event.clientX, event.clientY] }} onPointerUp={event => { const start = pointerStart.current; pointerStart.current = null; if (start && Math.hypot(start[0] - event.clientX, start[1] - event.clientY) < 4) selectPoint(event) }} onPointerCancel={() => { pointerStart.current = null }} onFocus={() => { setHasFocus(true); engine?.scene.input.setKeyboardEnabled(true) }} onBlur={() => { setHasFocus(false); if (engine) { engine.scene.input.setEnabled(false); engine.scene.input.keyDown = []; engine.scene.input.setEnabled(true); engine.scene.input.setKeyboardEnabled(false) } }} onKeyDown={event => { if (['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', ' '].includes(event.key)) event.preventDefault() }} onContextMenu={event => event.preventDefault()} />
      {!props.models.length && !objectCount && <div className="wb-model-empty"><Box size={32} /><strong>Din byggnad i 3D</strong><span>Ladda upp en IFC-modell för att visa byggnaden.</span></div>}
      {loading && <div className="wb-model-loading"><span className="wb-loading-dot" />Laddar modell…</div>}
      {showNotes && <section className="wb-notes-view" aria-label="Anteckningsöversikt">
        {engine && plugin.current && container.current && <ModelNotes engine={engine} annotations={plugin.current} stage={container.current} notes={visibleNotes} selectedId={props.selectedIssueId} objectsOpen={showObjects} onSelect={props.onIssueSelect} />}
        {!visibleNotes.length && <p className="wb-notes-empty" role="status">{availableNotes.length ? 'Inga anteckningar matchar urvalet.' : 'Inga anteckningar i visade modeller. Registrera ett problem på en plats för att börja.'}</p>}
        <div className="wb-notes-filters">
          <div className="wb-notes-heading"><MessageSquareText size={14} /><strong>Anteckningar</strong><span role="status">{visibleNotes.length} av {availableNotes.length}</span><button type="button" aria-label="Visa alla anteckningar" onClick={() => { setLocalLevel(''); props.onClearLevelFilter?.(); setNoteDiscipline(''); setNoteStatus('') }}>Visa alla</button></div>
          <div className="wb-notes-filter-fields">
            <label>Våningsplan<select aria-label="Anteckningar per våningsplan" value={activeLevel || ''} disabled={externalLevelMatches && !props.onClearLevelFilter} onChange={event => { setLocalLevel(event.target.value); if (externalLevelMatches) props.onClearLevelFilter?.() }}><option value="">Alla våningsplan</option>{levels.map(level => <option value={level.id} key={level.id}>{level.name}</option>)}</select></label>
            <label>Disciplin<select aria-label="Anteckningar per disciplin" value={noteDiscipline} onChange={event => setNoteDiscipline(event.target.value)}><option value="">Alla discipliner</option>{disciplines.map(discipline => <option value={discipline} key={discipline}>{discipline}</option>)}</select></label>
            <label>Status<select aria-label="Anteckningar per status" value={noteStatus} onChange={event => setNoteStatus(event.target.value)}><option value="">Alla statusar</option>{Object.entries(issueStatusLabel).map(([value, label]) => <option value={value} key={value}>{label}</option>)}</select></label>
          </div>
        </div>
      </section>}
      {showObjects && <aside className="wb-model-objects"><strong>Modellobjekt</strong><input placeholder="Sök namn eller typ" aria-label="Sök modellobjekt" value={search} onChange={event => setSearch(event.target.value)} /><div>{[...entityLookup.current.entries()].filter(([, value]) => `${value.object.name} ${value.object.type}`.toLocaleLowerCase().includes(search.toLocaleLowerCase())).slice(0, 150).map(([id, value]) => <button key={id} onClick={() => focusObject(id)}><Box size={12} /><span>{value.object.name}<small>{value.object.type}</small></span></button>)}</div></aside>}
      {selected && <aside className="wb-model-selection"><span className="wb-eyebrow">VALT OBJEKT</span><strong>{selected.object.name}</strong><span>{selected.object.type}</span><code>{selected.object.globalId ?? selected.object.id}</code>{Object.entries(selected.object.properties ?? {}).slice(0, 3).map(([key, value]) => <details key={key}><summary>{key}</summary><pre>{JSON.stringify(value, null, 2)}</pre></details>)}<small>Klickad plats sparas när du registrerar ett problem.</small></aside>}
      <div className="wb-model-navigation"><Move3D size={13} />{firstPerson ? hasFocus ? 'W A S D · Q/E höjd · dra för att titta' : 'Klicka i modellen för att gå med W A S D' : 'Dra för att rotera · scrolla för att zooma'}</div>
    </div>
    <footer className="wb-viewport-footer"><span>{loaded.current.size} modeller · {objectCount} objekt{[...loaded.current.values()].some(entry => entry.manifest.demo) ? ' · Demomodell' : ''}</span><span>{selected ? `${selected.point.map(value => value.toFixed(2)).join(' · ')} m` : 'Välj ett objekt för plats och information'}</span></footer>
  </section>
}
