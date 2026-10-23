import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { AnnotationsPlugin, SectionPlane, SceneModel, Viewer, XKTLoaderPlugin, math } from '@xeokit/xeokit-sdk'
import { Box, Eye, EyeOff, Home, Layers3, Map as MapIcon, MapPin, Maximize, MessageSquareText, Move3D, RotateCcw, Scissors, UserRound, X } from 'lucide-react'
import type { ModelManifest, ModelObject, ModelSource, ModelViewportProps, Point3 } from './types'
import { intersectSurface, type SurfaceHit } from './picking'
import { applyPose, cameraPose, EYE_HEIGHT, releaseSdkKeys, restoreCamera, saveCamera, startSurface } from './walk'
import { useWalkNavigation } from './useWalkNavigation'
import { groundIndex, moveOnGround, type GroundMesh } from './ground'
import { capturePlan, type PlanImage } from './planImage'
import { WalkControls } from './WalkControls'
import { WalkMap } from './WalkMap'
import { meshObjects } from './meshStream'
import { prepareMeshGeometry } from './meshGeometry'
import { storeyKey, decodeStoreys, encodeStoreys } from './storeys'
import { ModelObjectBrowser, ObjectProperties } from './ModelObjectBrowser'
import { ModelNotes } from './ModelNotes'
import { issueStatusLabel, requestId, type VisualCaptureInput } from '../types'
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
  const viewport = useRef<HTMLElement>(null)
  const [fullscreen, setFullscreen] = useState(false)
  const [overviewMap, setOverviewMap] = useState(false)
  const appliedRestore = useRef<ModelViewportProps['restoreLocation']>(null)
  const canvas = useRef<HTMLCanvasElement>(null)
  const container = useRef<HTMLDivElement>(null)
  const loaded = useRef(new Map<string, Loaded>())
  const entityLookup = useRef(new Map<string, { versionId: string; object: ModelObject }>())
  const section = useRef<SectionPlane | null>(null)
  const plugin = useRef<AnnotationsPlugin | null>(null)
  const callbacks = useRef(props); callbacks.current = props
  const pointerStart = useRef<{ id: number; x: number; y: number; moved: boolean } | null>(null)
  const pointers = useRef(new Set<number>())
  const [engine, setEngine] = useState<Viewer | null>(null)
  const [recovery, setRecovery] = useState(0)
  const [generation, setGeneration] = useState(0)
  const [loading, setLoading] = useState(false)
  const cancelLoading = useRef<(() => void) | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [selected, setSelected] = useState<{ entityId: string; object: ModelObject; versionId: string; point: Point3 } | null>(null)
  const selectedRef = useRef(selected); selectedRef.current = selected
  const [walkMode, setWalkMode] = useState<'orbit' | 'placing' | 'walking'>('orbit')
  const walkModeRef = useRef(walkMode); walkModeRef.current = walkMode
  const originalView = useRef<ReturnType<typeof saveCamera> | null>(null)
  const originalSectionActive = useRef<boolean | null>(null)
  const previousWalk = useRef<ReturnType<typeof saveCamera> | null>(null)
  const originalControl = useRef<{ navMode: 'orbit' | 'firstPerson' | 'planView'; followPointer: boolean; constrainVertical: boolean } | null>(null)
  const leaveWalk = useRef<(restore?: boolean) => void>(() => {})
  const [walkCandidate, setWalkCandidate] = useState<{ hit: SurfaceHit; versionId: string; object: ModelObject; confirm: boolean } | null>(null)
  const [confirmedFloor, setConfirmedFloor] = useState(false)
  const [walkMessage, setWalkMessage] = useState('')
  const [walkSite, setWalkSite] = useState<{ point: Point3; versionId: string; levelId?: string | null } | null>(null)
  const [walkSpeed, setWalkSpeed] = useState(1.4)
  const [mapOpen, setMapOpen] = useState(true)
  const [planImage, setPlanImage] = useState<PlanImage | null>(null)
  const [mapError, setMapError] = useState('')
  const mapCache = useRef<{ key: string; image: PlanImage } | null>(null)
  const [clip, setClip] = useState(false)
  const [clipAxis, setClipAxis] = useState<'x' | 'y' | 'z'>('y')
  const [clipRatio, setClipRatio] = useState(.5)
  const [showObjects, setShowObjects] = useState(false)
  const [showNotes, setShowNotes] = useState(false)
  const [noteDiscipline, setNoteDiscipline] = useState('')
  const [noteStatus, setNoteStatus] = useState('')
  const [hidden, setHidden] = useState<Set<string>>(new Set())
  const [localLevel, setLocalLevel] = useState('')
  const [hasFocus, setHasFocus] = useState(false)
  const [objectCount, setObjectCount] = useState(0)
  const [compactStage, setCompactStage] = useState(false)
  const ground = useRef<ReturnType<typeof groundIndex> | null>(null)
  const followGround = useCallback((from: ReturnType<typeof cameraPose>, target: ReturnType<typeof cameraPose>) => ground.current ? moveOnGround(from, target, ground.current) : from, [])
  const navigation = useWalkNavigation(engine, canvas, walkMode === 'walking' && props.active !== false && !loading && !(compactStage && mapOpen), walkSpeed, followGround)
  const sourceKey = props.models.map(sourceIdentity).join('|')
  const levels = [...loaded.current.values()].flatMap(entry => (entry.manifest.levels ?? []).map(level => ({ ...level,
    key: storeyKey(entry.source.id, sourceGeneration(entry), level.id), versionId: entry.source.id, modelName: entry.source.name })))
  // Explicit, generation-bound selection; never infer shared storeys from elevation.
  const chosenLevels: string[] = localLevel.startsWith('levels:') ? decodeStoreys(localLevel) : localLevel ? levels.filter(level => level.id === localLevel && level.versionId === props.restoreLocation?.modelVersionId).map(level => level.key) : []
  const activeLevel = localLevel
  useEffect(() => {
    if (!engine || loading || !loaded.current.size || props.active === false) { props.onVisualCaptureReady?.(null); return }
    const capture = (): VisualCaptureInput => {
      if (callbacks.current.active === false || cancelLoading.current || !canvas.current?.isConnected || !canvas.current.getClientRects().length || (engine.scene as Viewer['scene'] & { destroyed: boolean }).destroyed) throw new Error('Modellvyn är inte redo. Vänta tills laddningen är klar.')
      const models = [...loaded.current].map(([versionId, entry]) => ({ versionId, indexGenerationId: sourceGeneration(entry) ?? '' }))
      if (!models.length || models.some(model => !model.indexGenerationId)) throw new Error('Modellens generation är okänd. Öppna modellen igen.')
      if (!['perspective', 'ortho'].includes(engine.camera.projection)) throw new Error('Den här kameraprojektionen kan inte bifogas.')
      const camera = { eye: Array.from(engine.camera.eye), look: Array.from(engine.camera.look), up: Array.from(engine.camera.up), projection: engine.camera.projection === 'ortho' ? 'orthographic' as const : 'perspective' as const, fov: engine.camera.perspective.fov, scale: engine.camera.ortho.scale }
      const filters = { levelId: activeLevel, hiddenObjectIds: [...entityLookup.current.keys()].filter(id => !engine.scene.objects[id]?.visible), sectionPlanes: section.current?.active ? [{ pos: Array.from(section.current.pos), dir: Array.from(section.current.dir) }] : [], annotationsInImage: false }
      const selectedObject = selectedRef.current ? { versionId: selectedRef.current.versionId, objectId: selectedRef.current.object.id, indexGenerationId: sourceGeneration(loaded.current.get(selectedRef.current.versionId)) } : undefined
      const ratio = Math.min(1, 1536 / Math.max(canvas.current.clientWidth, canvas.current.clientHeight, 1)); const width = Math.max(1, Math.round(canvas.current.clientWidth * ratio)); const height = Math.max(1, Math.round(canvas.current.clientHeight * ratio))
      const imageDataUrl = engine.getSnapshot({ format: 'png', width, height })
      if (JSON.stringify([camera.eye, camera.look, camera.up]) !== JSON.stringify([Array.from(engine.camera.eye), Array.from(engine.camera.look), Array.from(engine.camera.up)])) throw new Error('Kameran ändrades medan bilden togs. Försök igen.')
      return { kind: 'model', captureId: requestId(), capturedAt: new Date().toISOString(), imageDataUrl, models, camera, filters, selectedObject }
    }
    props.onVisualCaptureReady?.(capture)
    return () => props.onVisualCaptureReady?.(null)
  }, [engine, loading, generation, props.active, props.onVisualCaptureReady, activeLevel, hidden, clip, clipAxis, clipRatio])
  const chooseLevels = (keys: string[]) => {
    setLocalLevel(encodeStoreys(keys))
    if (keys.length || chosenLevels.length) { try { for (const key of new Set([...keys, ...chosenLevels])) localStorage.setItem(`bim.storeys:${key}`, encodeStoreys(keys.includes(key) ? keys : [key])) } catch { /* optional local preferences */ } }
  }
  const choosePrimary = (key: string) => {
    let saved: string[] = []
    try { saved = decodeStoreys(localStorage.getItem(`bim.storeys:${key}`) ?? '') } catch { /* optional local preferences */ }
    if (!key) { setLocalLevel(''); return }
    setLocalLevel(encodeStoreys([key, ...saved.filter(other => other !== key && levels.some(level => level.key === other))]))
  }
  const matchesLevel = (versionId: string, levelId?: string | null) => !activeLevel || !!levelId && levels.some(level => level.versionId === versionId && level.id === levelId && chosenLevels.includes(level.key))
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
    return availableNotes.filter(note => {
      // Floor identity comes from the anchored object, never a guessed height.
      const sameLevel = matchesLevel(note.location.modelVersionId, note.level?.id)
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
      plugin.current.on('markerClicked', annotation => { if (annotation.id !== '__walk-start') { leaveWalk.current(); callbacks.current.onIssueSelect?.(annotation.id) } })
      loaded.current.clear(); entityLookup.current.clear(); appliedRestore.current = null; callbacks.current.onLoadedVersionsChange?.([]); setEngine(viewer); setError(null)
    } catch (cause) { setError(`3D-visningen kunde inte starta. ${(cause as Error).message}`); return }
    const target = canvas.current
    const lost = (event: Event) => {
      event.preventDefault(); cancelLoading.current?.(); leaveWalk.current()
      plugin.current = null; section.current = null; loaded.current.clear(); entityLookup.current.clear()
      setEngine(null); setObjectCount(0); setSelected(null); setLoading(false)
      callbacks.current.onLoadedVersionsChange?.([]); setError('Grafiken avbröts. Starta om 3D-visningen; övrigt arbete finns kvar.')
    }
    const restored = () => { setEngine(null); setRecovery(value => value + 1) }
    // SDK 2.6.114 destroys its viewer on context loss. Cancel staging first,
    // then avoid a second destroy when React cleans up the already-dead scene.
    target.addEventListener('webglcontextlost', lost, true); target.addEventListener('webglcontextrestored', restored)
    const resize = new ResizeObserver(() => { navigation.stop(); setCompactStage((container.current?.clientHeight ?? 0) < 480); if (!(viewer.scene as Viewer['scene'] & { destroyed: boolean }).destroyed) viewer.scene.render(true) })
    resize.observe(container.current)
    return () => { cancelLoading.current?.(); resize.disconnect(); target.removeEventListener('webglcontextlost', lost, true); target.removeEventListener('webglcontextrestored', restored); plugin.current = null; section.current = null; loaded.current.clear(); entityLookup.current.clear(); if (!(viewer.scene as Viewer['scene'] & { destroyed: boolean }).destroyed) viewer.destroy(); callbacks.current.onLoadedVersionsChange?.([]) }
  }, [recovery])

  useEffect(() => {
    if (!engine) return
    navigation.stop()
    const abort = new AbortController(); let cancelled = false; let committed = false; const staged: Loaded[] = []
    const disposeStaged = () => staged.splice(0).forEach(entry => { if (loaded.current.get(entry.source.id)?.model !== entry.model) entry.model.destroy() })
    const cancel = () => { cancelled = true; abort.abort(); disposeStaged() }
    cancelLoading.current = cancel
    setLoading(true); setError(null)
    const load = async () => {
      try {
        const next = new Map<string, Loaded>()
        for (const source of props.models) {
          if (cancelled) return
          const previous = loaded.current.get(source.id)
          if (previous && sourceIdentity(previous.source) === sourceIdentity(source)) { next.set(source.id, previous); continue }
          const manifestUrl = new URL(localUrl(source.manifestUrl ?? `/api/v1/model-versions/${source.id}/manifest`))
          manifestUrl.searchParams.set('view', 'viewer')
          const manifest = source.manifest ?? await (await fetchFile(manifestUrl.toString(), abort.signal)).json() as ModelManifest
          abort.signal.throwIfAborted()
          const url = source.artifactUrl ?? manifest.artifactUrl ?? `/api/v1/model-versions/${source.id}/artifact`
          const generationId = manifest.indexGenerationId ?? (source.manifestUrl ? new URL(source.manifestUrl, window.location.href).searchParams.get('generationId') : null)
          if (previous && generationId && sourceGeneration(previous) === generationId) { next.set(source.id, { ...previous, source }); continue }
          const sceneId = source.id + (generationId ? `:${encodeURIComponent(generationId)}` : '')
          let model: SceneModel
          const objectMap = new Map<string, ModelObject>()
          if (manifest.format === 'mesh-json') {
            const response = await fetchFile(url, abort.signal)
            abort.signal.throwIfAborted()
            model = new SceneModel(engine.scene, { id: `model:${sceneId}`, isModel: true, visible: false, edges: true, dtxEnabled: false, maxGeometryBatchSize: 250000 })
            const entry: Loaded = { source, manifest, model, objects: objectMap }; staged.push(entry)
            let index = 0; let yieldedAt = performance.now()
            for await (const object of meshObjects(response, abort.signal)) {
              if (cancelled) return
              if (!object.positions?.length || !object.indices?.length) continue
              const meshId = `mesh:${sceneId}:${index++}`; const entityId = `object:${sceneId}:${object.id}`
              const config = { id: meshId, primitive: 'triangles', ...prepareMeshGeometry(object),
                color: object.color ?? [.75, .78, .79], opacity: object.opacity ?? 1 }
              // SDK declarations mark unused compressed attributes as required.
              const accepted = model.createMesh(config as unknown as Parameters<SceneModel['createMesh']>[0])
              if (!accepted) throw new Error(`Kunde inte skapa geometri för ${object.name}.`)
              model.createEntity({ id: entityId, meshIds: [meshId], isObject: true, edges: true })
              objectMap.set(entityId, object)
              // Let navigation/cancellation run while large disciplines stage.
              if (performance.now() - yieldedAt >= 12) {
                await new Promise<void>(resolve => setTimeout(resolve, 0))
                abort.signal.throwIfAborted(); yieldedAt = performance.now()
              }
            }
            abort.signal.throwIfAborted()
            if (!objectMap.size) throw new Error('Modellen saknar läsbar 3D-geometri.')
            model.finalize()
            next.set(source.id, entry)
          } else if (manifest.format === 'xkt') {
            const bytes = await (await fetchFile(url, abort.signal)).arrayBuffer()
            if (cancelled) return
            const loader = new XKTLoaderPlugin(engine, { id: `xkt:${source.id}` })
            try { model = loader.load({ id: `model:${sceneId}`, xkt: bytes, globalizeObjectIds: true, edges: true, dtxEnabled: false }) }
            catch (cause) { loader.destroy(); throw cause }
            model.visible = false
            const entry: Loaded = { source, manifest, model, objects: objectMap }; staged.push(entry)
            let loadedId: string | undefined; let errorId: string | undefined
            const cancelledLoad = () => rejectLoad?.(abort.signal.reason)
            let rejectLoad: ((reason: unknown) => void) | undefined
            try {
              await new Promise<void>((resolve, reject) => {
                rejectLoad = reject
                loadedId = model.on('loaded', () => resolve())
                errorId = model.on('error', message => reject(new Error(message)))
                abort.signal.addEventListener('abort', cancelledLoad, { once: true })
                if (abort.signal.aborted) cancelledLoad()
              })
            } finally { if (loadedId) model.off(loadedId); if (errorId) model.off(errorId); abort.signal.removeEventListener('abort', cancelledLoad); loader.destroy() }
            abort.signal.throwIfAborted()
            const metadata = new Map(manifest.objects.map(object => [object.id, object]))
            for (const [id, entity] of Object.entries(model.objects)) {
              const originalId = entity.originalSystemId || id
              objectMap.set(id, metadata.get(originalId) ?? { id: originalId, name: originalId, type: 'Objekt' })
            }
            next.set(source.id, entry)
          } else throw new Error('Modellformatet stöds inte av denna visare.')
        }
        if (cancelled) { disposeStaged(); return }
        const hadModels = loaded.current.size > 0
        const preservedCamera = saveCamera(engine.camera)
        const preservedPlane = section.current ? { pos: Array.from(section.current.pos), dir: Array.from(section.current.dir) } : null
        leaveWalk.current()
        // Commit the complete replacement only after every requested file loads.
        for (const [id, old] of loaded.current) if (next.get(id)?.model !== old.model) old.model.destroy()
        loaded.current = next; committed = true; staged.length = 0; entityLookup.current.clear()
        for (const [versionId, entry] of next) { entry.model.visible = true; for (const [id, object] of entry.objects) entityLookup.current.set(id, { versionId, object }) }
        setHidden(previous => new Set([...previous].filter(id => entityLookup.current.has(id))))
        setSelected(previous => previous && entityLookup.current.has(previous.entityId) ? previous : null)
        if (selectedRef.current && !entityLookup.current.has(selectedRef.current.entityId)) callbacks.current.onObjectSelected?.(null)
        if (!hadModels) { section.current?.destroy(); section.current = null; setClip(false); setLocalLevel('') }
        else {
          restoreCamera(engine.camera, preservedCamera)
          if (preservedPlane) {
            const axis = preservedPlane.dir.findIndex(value => Math.abs(value) > .5)
            const bounds = Array.from(engine.scene.aabb)
            if (axis >= 0 && validBounds(bounds)) setClipRatio((preservedPlane.pos[axis] - bounds[axis]) / (bounds[axis + 3] - bounds[axis] || 1))
          }
          setLocalLevel(previous => {
            if (!previous.startsWith('levels:')) return previous
            const available = new Set([...next.values()].flatMap(entry => (entry.manifest.levels ?? []).map(level => storeyKey(entry.source.id, sourceGeneration(entry), level.id))))
            const kept = decodeStoreys(previous).filter(key => available.has(key))
            return encodeStoreys(kept)
          })
        }
        setObjectCount(entityLookup.current.size); setGeneration(value => value + 1)
        callbacks.current.onLoadedVersionsChange?.([...next.keys()])
        if (!hadModels && next.size && validBounds(Array.from(engine.scene.aabb))) {
          const bounds = Array.from(engine.scene.aabb); const center = [0, 1, 2].map(axis => (bounds[axis] + bounds[axis + 3]) / 2)
          const size = Math.max(bounds[3] - bounds[0], bounds[4] - bounds[1], bounds[5] - bounds[2], 1)
          engine.camera.eye = [center[0] + size, center[1] + size * .8, center[2] + size]
          engine.camera.look = center; engine.camera.up = [0, 1, 0]
          engine.cameraFlight.jumpTo({ aabb: bounds, fit: true })
        }
      } catch (cause) {
        disposeStaged()
        if (!cancelled) setError(`Kunde inte läsa modellvyn. ${(cause as Error).message} Föregående fungerande vy behålls.`)
      } finally {
        if (!committed) disposeStaged()
        if (cancelLoading.current === cancel) cancelLoading.current = null
        if (!cancelled) setLoading(false)
      }
    }
    void load()
    return cancel
  }, [engine, sourceKey])

  useEffect(() => {
    if (!engine) return
    for (const [id, { object, versionId }] of entityLookup.current) {
      const entity = engine.scene.objects[id]
      if (entity) entity.visible = !hidden.has(id) && (!object.levelId || matchesLevel(versionId, object.levelId))
    }
  }, [engine, generation, hidden, activeLevel])
  useEffect(() => {
    if (!engine) return
    releaseSdkKeys(engine)
    engine.cameraControl.active = props.active !== false && walkMode !== 'walking'
    if (props.active !== false && walkMode !== 'walking' && document.activeElement === canvas.current) engine.scene.input.setKeyboardEnabled(true)
  }, [engine, walkMode, props.active])
  useEffect(() => {
    if (!engine || !walkSite || (!(walkMode === 'walking' && mapOpen) && !overviewMap) || loading || props.active === false) return
    const entry = loaded.current.get(walkSite.versionId)
    if (!entry) return
    const key = JSON.stringify([sourceGeneration(entry), generation, walkSite, [...hidden], clip, clipAxis, clipRatio])
    navigation.stop(); setMapError('')
    if (mapCache.current?.key === key) { setPlanImage(mapCache.current.image); return }
    try {
      const ids = [...entry.objects].filter(([id, object]) => engine.scene.objects[id]?.visible && (!walkSite.levelId || !object.levelId || object.levelId === walkSite.levelId)).map(([id, object]) => ({ id, type: object.type }))
      const image = capturePlan(engine, ids, walkSite.point)
      mapCache.current = { key, image }; setPlanImage(image)
    } catch (cause) { setPlanImage(null); setMapError(`Planen kunde inte skapas. ${(cause as Error).message}`) }
  }, [engine, generation, walkMode, walkSite, mapOpen, loading, hidden, clip, clipAxis, clipRatio, props.active, overviewMap])
  const previousLevel = useRef(activeLevel)
  useEffect(() => {
    if (previousLevel.current !== activeLevel && walkModeRef.current !== 'orbit') {
      beginPlacement(); previousWalk.current = null; setWalkSite(null)
    }
    if (previousLevel.current !== activeLevel) { setOverviewMap(false); setPlanImage(null); mapCache.current = null }
    previousLevel.current = activeLevel
  }, [activeLevel])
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
    const annotations = plugin.current
    if (!annotations || !walkCandidate || walkMode !== 'placing') return
    const marker = annotations.createAnnotation({ id: '__walk-start', worldPos: walkCandidate.hit.point, occludable: false,
      markerHTML: '<span class="wb-walk-start-marker" aria-hidden="true">◎</span>', markerShown: true, labelShown: false })
    return () => { marker.destroy() }
  }, [engine, walkCandidate, walkMode])
  useEffect(() => {
    const location = props.restoreLocation
    if (!engine || !location || appliedRestore.current === location || !loaded.current.has(location.modelVersionId)) return
    if (location.indexGenerationId && sourceGeneration(loaded.current.get(location.modelVersionId)) !== location.indexGenerationId) return
    const required = location.visibleModelVersionIds ?? [location.modelVersionId]
    if (required.some(id => !loaded.current.has(id))) { setError('Den sparade vyn kräver andra modellrevisioner. Visa dessa för att återställa platsen.'); return }
    appliedRestore.current = location
    leaveWalk.current()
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
        const bounds = Array.from(engine.scene.objects[match[0]].aabb)
        setHidden(previous => { const next = new Set(previous); next.delete(match[0]); return next })
        engine.scene.setObjectsSelected(engine.scene.selectedObjectIds, false); engine.scene.setObjectsSelected([match[0]], true)
        // Bounds center is only a view target. Never publish it as a picked issue anchor.
        const point = location.point ?? [0, 1, 2].map(axis => (bounds[axis] + bounds[axis + 3]) / 2) as Point3
        setSelected({ entityId: match[0], object: match[1].object, versionId: location.modelVersionId, point })
        if (!location.camera) {
          // Tiny fittings otherwise put the camera inside its near clipping plane.
          const viewBounds = [...bounds]
          for (let axis = 0; axis < 3; axis++) {
            const centre = (bounds[axis] + bounds[axis + 3]) / 2
            const radius = Math.max((bounds[axis + 3] - bounds[axis]) / 2, .25)
            viewBounds[axis] = centre - radius; viewBounds[axis + 3] = centre + radius
          }
          engine.cameraFlight.flyTo({ aabb: viewBounds, duration: .5 })
        }
      } else setError('Objektet finns inte i den sparade modellens visningsgeometri.')
    } else {
      engine.scene.setObjectsSelected(engine.scene.selectedObjectIds, false); setSelected(null)
      const bounds = Array.from(engine.scene.aabb)
      if (!location.camera && validBounds(bounds)) engine.cameraFlight.flyTo({ aabb: bounds, fit: true, duration: .5 })
    }
  }, [engine, generation, props.restoreLocation])

  function selectPoint(event: React.PointerEvent<HTMLCanvasElement>) {
    if (!engine || event.button !== 0) return
    if (walkModeRef.current === 'placing') { setWalkCandidate(null); setConfirmedFloor(false); setWalkMessage('Ingen användbar golvträff här. Välj en synlig golvyta.') }
    event.currentTarget.focus()
    const rect = event.currentTarget.getBoundingClientRect()
    const canvasPosition = [event.clientX - rect.left, event.clientY - rect.top]
    const result = engine.scene.pick({ canvasPos: canvasPosition, pickSurface: true, pickSurfacePrecision: true })
    if (!result?.entity || !result.worldPos) { if (walkModeRef.current === 'placing') { setWalkCandidate(null); setWalkMessage('Ingen golvyta här. Välj en synlig yta i modellen.') } return }
    const entityId = String(result.entity.id)
    const info = entityLookup.current.get(entityId); if (!info) return
    if (walkModeRef.current !== 'placing') callbacks.current.onObjectSelected?.({ versionId: info.versionId, objectId: info.object.id, indexGenerationId: sourceGeneration(loaded.current.get(info.versionId)), name: info.object.name })
    const geometry = info.object.positions && info.object.indices ? { positions: info.object.positions, indices: info.object.indices } : loaded.current.get(info.versionId)?.model.objects[entityId]?.getGeometryData()
    if (!geometry) return
    const rayOrigin = [0, 0, 0]; const rayDirection = [0, 0, 0]
    // This public SDK math helper is missing from this version's .d.ts.
    const rayMath = math as typeof math & { canvasPosToWorldRay: (canvas: HTMLCanvasElement, view: number[], projection: number[], mode: string, position: number[], origin: number[], direction: number[]) => void }
    rayMath.canvasPosToWorldRay(event.currentTarget, engine.camera.viewMatrix, engine.camera.projMatrix, engine.camera.projection, canvasPosition, rayOrigin, rayDirection)
    const hit = intersectSurface(geometry.positions, geometry.indices, rayOrigin, rayDirection, section.current?.active ? [{ pos: Array.from(section.current.pos), dir: Array.from(section.current.dir) }] : [])
    if (walkModeRef.current === 'placing') {
      setConfirmedFloor(false)
      const kind = hit ? startSurface(info.object.type, hit) : 'reject'
      setWalkCandidate(hit && kind !== 'reject' ? { hit, object: info.object, versionId: info.versionId, confirm: kind === 'confirm' } : null)
      setWalkMessage(kind === 'reject' ? 'Välj en uppåtvänd golvyta. Väggar, takundersidor och inredning kan inte användas.' : '')
      return
    }
    const point = hit?.point
    if (!point) { setError('Ingen exakt yta kunde träffas. Välj en punkt längre från objektets kant.'); return }
    setError(null)
    engine.scene.setObjectsSelected(engine.scene.selectedObjectIds, false); engine.scene.setObjectsSelected([entityId], true)
    setSelected({ entityId, object: info.object, versionId: info.versionId, point })
    const location = { kind: 'model' as const, modelVersionId: info.versionId, objectId: info.object.id, indexGenerationId: sourceGeneration(loaded.current.get(info.versionId)), point,
      camera: { eye: Array.from(engine.camera.eye), look: Array.from(engine.camera.look), up: Array.from(engine.camera.up) },
      visibleModelVersionIds: [...loaded.current.keys()], filters: { levelId: activeLevel || '', hiddenObjectIds: [...hidden],
        sectionPlanes: section.current?.active ? [{ pos: Array.from(section.current.pos), dir: Array.from(section.current.dir) }] : [], projection: engine.camera.projection } }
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
    leaveWalk.current()
    setHidden(new Set()); setClip(false); setSelected(null); setLocalLevel(''); setOverviewMap(false); callbacks.current.onObjectSelected?.(null)
    engine.scene.setObjectsSelected(engine.scene.selectedObjectIds, false)
    if (objectCount) engine.cameraFlight.jumpTo({ aabb: Array.from(engine.scene.aabb), fit: true })
  }
  function focusObject(entityId: string) {
    if (!engine) return
    leaveWalk.current()
    const info = entityLookup.current.get(entityId); if (!info) return
    callbacks.current.onObjectSelected?.({ versionId: info.versionId, objectId: info.object.id, indexGenerationId: sourceGeneration(loaded.current.get(info.versionId)), name: info.object.name })
    const bounds = Array.from(engine.scene.objects[entityId].aabb)
    setSelected({ entityId, object: info.object, versionId: info.versionId, point: [0, 1, 2].map(axis => (bounds[axis] + bounds[axis + 3]) / 2) as Point3 })
    setHidden(previous => { const next = new Set(previous); next.delete(entityId); return next }); setLocalLevel('')
    engine.scene.setObjectsSelected(engine.scene.selectedObjectIds, false); engine.scene.setObjectsSelected([entityId], true)
    engine.cameraFlight.flyTo({ aabb: Array.from(engine.scene.objects[entityId].aabb), duration: .5 })
  }
  function exitWalk(restore = false) {
    navigation.stop()
    ground.current = null
    if (engine && originalView.current) {
      releaseSdkKeys(engine); engine.cameraFlight.cancel()
      if (restore) restoreCamera(engine.camera, originalView.current)
      if (originalControl.current) Object.assign(engine.cameraControl, originalControl.current)
      if (section.current && originalSectionActive.current !== null) section.current.active = originalSectionActive.current
      engine.cameraControl.active = props.active !== false
    }
    originalView.current = null; originalControl.current = null; originalSectionActive.current = null; previousWalk.current = null
    walkModeRef.current = 'orbit'; setWalkMode('orbit'); setWalkCandidate(null); setWalkSite(null); setPlanImage(null); mapCache.current = null; setWalkMessage('')
  }
  leaveWalk.current = exitWalk
  function beginPlacement() {
    if (!engine || !objectCount || loading) return
    navigation.stop(); releaseSdkKeys(engine); engine.cameraFlight.cancel()
    if (walkModeRef.current === 'orbit') {
      originalView.current = saveCamera(engine.camera)
      originalSectionActive.current = section.current?.active ?? null
      originalControl.current = { navMode: engine.cameraControl.navMode, followPointer: engine.cameraControl.followPointer, constrainVertical: engine.cameraControl.constrainVertical }
    } else if (walkModeRef.current === 'walking') {
      previousWalk.current = saveCamera(engine.camera)
      if (originalView.current) restoreCamera(engine.camera, originalView.current)
      if (section.current && originalSectionActive.current !== null) section.current.active = originalSectionActive.current
    }
    engine.cameraControl.active = props.active !== false; engine.cameraControl.navMode = 'orbit'
    walkModeRef.current = 'placing'; setWalkMode('placing'); setWalkCandidate(null); setWalkMessage(''); setConfirmedFloor(false)
  }
  function startWalking() {
    if (!engine || loading || !walkCandidate || (walkCandidate.confirm && !confirmedFloor)) return
    navigation.stop(); releaseSdkKeys(engine); engine.cameraFlight.cancel()
    const surfaces: GroundMesh[] = []
    for (const [versionId, entry] of loaded.current) for (const [id, object] of entry.objects) {
      if (!/^Ifc(Slab|Covering|Stair|StairFlight|Ramp|RampFlight)$/i.test(object.type) && !(versionId === walkCandidate.versionId && object.id === walkCandidate.object.id)) continue
      const entity = engine.scene.objects[id]; if (!entity) continue
      let geometry = object.positions && object.indices ? { positions: object.positions, indices: object.indices } : null
      surfaces.push({ bounds: Array.from(entity.aabb), visible: () => !!engine.scene.objects[id]?.visible,
        geometry: () => { try { return geometry ?? (geometry = entity.getGeometryData()) } catch { return null } } })
    }
    ground.current = groundIndex(surfaces)
    const pose = cameraPose(engine.camera); pose.eye = [...walkCandidate.hit.point]; pose.eye[1] += EYE_HEIGHT; pose.pitch = 0
    engine.cameraControl.active = false; engine.camera.projection = 'perspective'
    originalSectionActive.current = section.current?.active ?? null
    if (section.current) section.current.active = false
    applyPose(engine.camera, pose)
    setWalkSite({ point: walkCandidate.hit.point, versionId: walkCandidate.versionId, levelId: walkCandidate.object.levelId })
    setMapOpen((container.current?.clientWidth ?? 0) >= 700 && (container.current?.clientHeight ?? 0) >= 520)
    previousWalk.current = null; walkModeRef.current = 'walking'; setWalkMode('walking'); setWalkCandidate(null); canvas.current?.focus()
  }
  function cancelPlacement() {
    if (engine && previousWalk.current) {
      restoreCamera(engine.camera, previousWalk.current); previousWalk.current = null
      if (section.current) section.current.active = false
      walkModeRef.current = 'walking'; setWalkMode('walking'); setWalkCandidate(null); canvas.current?.focus()
    } else exitWalk(true)
  }
  useEffect(() => {
    if (walkMode === 'orbit' || props.active === false) return
    const escapeWalk = (event: KeyboardEvent) => { if (event.key === 'Escape' && !(event.target instanceof Element && event.target.closest('dialog'))) { event.preventDefault(); if (walkModeRef.current === 'placing') cancelPlacement(); else exitWalk(true) } }
    window.addEventListener('keydown', escapeWalk)
    return () => window.removeEventListener('keydown', escapeWalk)
  })
  useEffect(() => {
    const update = () => setFullscreen(document.fullscreenElement === viewport.current)
    document.addEventListener('fullscreenchange', update)
    return () => document.removeEventListener('fullscreenchange', update)
  }, [])
  function openPlan() {
    if (!engine || loading) return
    if (overviewMap) { setOverviewMap(false); return }
    const choice = [...entityLookup.current].find(([id, value]) => engine.scene.objects[id]?.visible && /^Ifc(Slab|Covering)$/i.test(value.object.type) && matchesLevel(value.versionId, value.object.levelId))
    if (!choice) { setError('Ingen synlig golvyta för modellplanen. Välj en våning eller visa fler objekt.'); return }
    const bounds = Array.from(engine.scene.objects[choice[0]].aabb)
    setWalkSite({ point: [(bounds[0] + bounds[3]) / 2, bounds[4], (bounds[2] + bounds[5]) / 2], versionId: choice[1].versionId, levelId: choice[1].object.levelId })
    setOverviewMap(true)
  }
  function navigatePlan(point: Point3) {
    if (!engine || !walkSite || loading) return
    let candidate: typeof walkCandidate = null
    for (const [id, info] of entityLookup.current) {
      const entity = engine.scene.objects[id]
      if (!entity?.visible || !matchesLevel(info.versionId, info.object.levelId)) continue
      const bounds = entity.aabb
      if (point[0] < bounds[0] || point[0] > bounds[3] || point[2] < bounds[2] || point[2] > bounds[5]) continue
      let geometry
      try { geometry = info.object.positions && info.object.indices ? info.object : entity.getGeometryData() } catch { continue }
      if (!geometry?.positions || !geometry.indices) continue
      const hit = intersectSurface(geometry.positions, geometry.indices, [point[0], walkSite.point[1] + 1.2, point[2]], [0,-1,0], section.current?.active ? [{ pos: Array.from(section.current.pos), dir: Array.from(section.current.dir) }] : [], .65)
      if (!hit || Math.abs(hit.point[1] - walkSite.point[1]) > .6) continue
      const kind = startSurface(info.object.type, hit)
      if (kind === 'reject' || candidate && hit.distance >= candidate.hit.distance) continue
      candidate = { hit, versionId: info.versionId, object: info.object, confirm: kind === 'confirm' }
    }
    if (!candidate) { setMapError('Ingen giltig golvyta här. Välj en annan punkt.'); return }
    beginPlacement(); setWalkCandidate(candidate); setConfirmedFloor(false); setOverviewMap(false)
  }
  return <section ref={viewport} className={`wb-viewport wb-model wb-walk-${walkMode}${compactStage ? ' wb-walk-compact' : ''}`} aria-label="3D-modell">
    <div className="wb-viewport-toolbar wb-model-tools" role="toolbar" aria-label="Modellverktyg"><button onClick={reset} title="Visa hela modellen"><Home size={15} />Visa hela modellen</button><button title="Anteckningar" aria-label="Anteckningar" aria-pressed={showNotes} className={showNotes ? 'active' : ''} onClick={() => setShowNotes(value => !value)}><MessageSquareText size={15} />Anteckningar</button><button title="Gå i modellen" aria-pressed={walkMode !== 'orbit'} className={walkMode !== 'orbit' ? 'active' : ''} disabled={!objectCount || loading} onClick={() => walkMode === 'orbit' ? beginPlacement() : exitWalk(true)}><UserRound size={15} />Gå i modellen</button><button title="Snitt" aria-pressed={clip} className={clip ? 'active' : ''} onClick={() => setClip(value => !value)}><Scissors size={15} />Snitt</button><button title="Dölj valt objekt" disabled={!selected} onClick={() => { if (selected) { setHidden(previous => new Set(previous).add(selected.entityId)); setSelected(null) } }}><EyeOff size={15} />Dölj</button><button title="Visa dolda objekt" aria-label="Visa dolda objekt" disabled={!hidden.size} onClick={() => setHidden(new Set())}><Eye size={15} /></button><button title="Objekt" className={showObjects ? 'active' : ''} onClick={() => setShowObjects(value => !value)}><Layers3 size={15} />Objekt</button><button title="Modellplan" aria-pressed={overviewMap} disabled={!objectCount || loading} onClick={openPlan}><MapIcon size={15} />Modellplan</button><span className="wb-toolbar-spacer" />{levels.length > 0 && <label className="wb-model-level"><span>Modellens våningsplan</span><select aria-label="Modellens våningsplan" value={chosenLevels[0] || ''} onChange={event => choosePrimary(event.target.value)}><option value="">Alla våningsplan</option>{levels.map(level => <option key={level.key} value={level.key}>{level.name} · {level.modelName}</option>)}</select></label>}<button aria-label={fullscreen ? "Lämna helskärm" : "Helskärm"} title={fullscreen ? "Lämna helskärm" : "Helskärm"} onClick={() => { const action = fullscreen ? document.exitFullscreen() : viewport.current?.requestFullscreen?.(); void action?.catch(() => setError('Helskärm kunde inte öppnas.')) }}><Maximize size={15} />{fullscreen ? 'Lämna helskärm' : ''}</button></div>
    {chosenLevels.length > 0 && <details className="wb-level-group"><summary>Våningsurval · {chosenLevels.length} modellplan</summary><p>Välj uttryckligen vilka modellvåningar som hör ihop.</p>{levels.map(level => <label key={level.key}><input type="checkbox" checked={chosenLevels.includes(level.key)} onChange={event => chooseLevels(event.target.checked ? [...chosenLevels, level.key] : chosenLevels.filter(key => key !== level.key))} />{level.name} · {level.modelName}</label>)}</details>}
    {clip && <div className="wb-tool-options"><span>Snittplan</span><select aria-label="Snittaxel" value={clipAxis} onChange={event => setClipAxis(event.target.value as 'x' | 'y' | 'z')}><option value="x">X</option><option value="y">Höjd</option><option value="z">Z</option></select><input aria-label="Snittposition" type="range" min="0" max="1" step=".005" value={clipRatio} onChange={event => setClipRatio(+event.target.value)} /></div>}
    {error && <div className="wb-viewport-error" role="alert">{error}<button onClick={() => { setEngine(null); setRecovery(value => value + 1) }}><RotateCcw size={13} />Starta om 3D</button></div>}
    <div className="wb-model-stage" ref={container}>
      {overviewMap && engine && <WalkMap viewer={engine} floorY={walkSite?.point[1] ?? 0} image={planImage} error={mapError} showPosition={false} title="Modellplan · välj startplats" onClose={() => setOverviewMap(false)} onNavigate={navigatePlan} />}
      {walkMode === 'placing' && <div className="wb-walk-placement" role="region" aria-label="Välj startplats">
        <header><UserRound size={18} aria-hidden="true" /><strong>Välj startplats</strong><button aria-label="Avbryt" title="Avbryt (Esc)" onClick={cancelPlacement}><X size={17} /></button></header>
        <p>{walkCandidate ? 'Kontrollera den markerade startplatsen.' : 'Klicka på ett golv i modellen.'}</p>
        {walkCandidate && <>
          <div className="wb-walk-surface" role="status"><MapPin size={16} aria-hidden="true" /><span><small>Vald yta</small><strong>{walkCandidate.object.name}</strong></span></div>
          {walkCandidate.confirm && <label><input type="checkbox" checked={confirmedFloor} onChange={event => setConfirmedFloor(event.target.checked)} />Jag bekräftar att ytan är ett golv</label>}
        </>}
        {walkMessage && <p className="wb-walk-placement-message" role="status">{walkMessage}</p>}
        <footer><small>Ögonhöjd 1,65 m</small>{walkCandidate && <button className="wb-walk-primary" disabled={loading || (walkCandidate.confirm && !confirmedFloor)} onClick={startWalking}>Starta här</button>}</footer>
      </div>}
      {walkMode === 'walking' && engine && <>
        {mapOpen && <WalkMap viewer={engine} floorY={walkSite?.point[1] ?? 0} image={planImage} error={mapError} onNavigate={navigatePlan} title={[loaded.current.get(walkSite?.versionId ?? '')?.source.name, loaded.current.get(walkSite?.versionId ?? '')?.manifest.levels?.find(level => level.id === walkSite?.levelId)?.name ?? 'Vald höjd'].filter(Boolean).join(' · ')} onClose={() => setMapOpen(false)} />}
        <WalkControls canvas={canvas} enabled={props.active !== false && !loading && !(compactStage && mapOpen)} speed={walkSpeed} onSpeed={setWalkSpeed} mapOpen={mapOpen} onMap={() => setMapOpen(value => !value)} onPlace={beginPlacement} onExit={() => exitWalk(true)} onMove={navigation.move} onStop={navigation.stop} />
        {navigation.blocked ? <span className="wb-walk-paused" role="status">Ingen tillgänglig stödyta · visa fler våningar eller välj ny startplats</span> : !hasFocus && <span className="wb-walk-paused">Klicka i modellen för tangentstyrning</span>}
      </>}
      <canvas key={recovery} ref={canvas} className="wb-model-canvas" tabIndex={0} aria-label="Interaktiv 3D-modell. Klicka för fokus och välj en plats." onPointerDown={event => { event.currentTarget.focus(); if (!pointers.current.size) pointerStart.current = { id: event.pointerId, x: event.clientX, y: event.clientY, moved: false }; else if (pointerStart.current) pointerStart.current.moved = true; pointers.current.add(event.pointerId) }} onPointerMove={event => { const start = pointerStart.current; if (start?.id === event.pointerId && Math.hypot(start.x - event.clientX, start.y - event.clientY) >= 4) start.moved = true }} onPointerUp={event => { const start = pointerStart.current; if (start?.id === event.pointerId) { pointerStart.current = null; if (!start.moved && pointers.current.size === 1 && Math.hypot(start.x - event.clientX, start.y - event.clientY) < 4) selectPoint(event) } pointers.current.delete(event.pointerId) }} onPointerCancel={() => { pointerStart.current = null; pointers.current.clear() }} onLostPointerCapture={event => { pointerStart.current = null; pointers.current.delete(event.pointerId) }} onFocus={() => { setHasFocus(true); if (walkModeRef.current !== 'walking' && props.active !== false) engine?.scene.input.setKeyboardEnabled(true) }} onBlur={() => { setHasFocus(false); navigation.stop(); if (engine) releaseSdkKeys(engine) }} onKeyDown={event => { if (['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', ' '].includes(event.key)) event.preventDefault() }} onContextMenu={event => event.preventDefault()} />
      {!loading && !error && !props.models.length && !objectCount && <div className="wb-model-empty"><Box size={32} /><strong>{props.totalModelCount === 0 ? 'Inga modellfiler ännu' : 'Inga modeller valda'}</strong><span>{props.totalModelCount === 0 ? 'Ladda upp IFC i Projektinnehåll för att visa byggnaden.' : 'Öppna Projektinnehåll och markera modeller att visa.'}</span></div>}
      {loading && <div className="wb-model-loading" role="status"><span className="wb-loading-dot" />Laddar modell…<button type="button" onClick={() => { cancelLoading.current?.(); setLoading(false); setError('Laddningen avbröts. Föregående fungerande vy behålls.') }}>Avbryt laddning</button></div>}
      {showNotes && <section className="wb-notes-view" aria-label="Anteckningsöversikt">
        {engine && plugin.current && container.current && <ModelNotes engine={engine} annotations={plugin.current} stage={container.current} notes={visibleNotes} selectedId={props.selectedIssueId} objectsOpen={showObjects} onSelect={props.onIssueSelect} />}
        {!visibleNotes.length && <p className="wb-notes-empty" role="status">{availableNotes.length ? 'Inga anteckningar matchar urvalet.' : 'Inga anteckningar i visade modeller. Registrera ett problem på en plats för att börja.'}</p>}
        <div className="wb-notes-filters">
          <div className="wb-notes-heading"><MessageSquareText size={14} /><strong>Anteckningar</strong><span role="status">{visibleNotes.length} av {availableNotes.length}</span><button type="button" aria-label="Visa alla anteckningar" onClick={() => { setLocalLevel(''); setNoteDiscipline(''); setNoteStatus('') }}>Visa alla</button></div>
          <div className="wb-notes-filter-fields">
            <span>Modellvåning: {chosenLevels.length ? levels.filter(level => chosenLevels.includes(level.key)).map(level => `${level.name} · ${level.modelName}`).join(', ') : 'Alla våningsplan'}</span>
            <label>Disciplin<select aria-label="Anteckningar per disciplin" value={noteDiscipline} onChange={event => setNoteDiscipline(event.target.value)}><option value="">Alla discipliner</option>{disciplines.map(discipline => <option value={discipline} key={discipline}>{discipline}</option>)}</select></label>
            <label>Status<select aria-label="Anteckningar per status" value={noteStatus} onChange={event => setNoteStatus(event.target.value)}><option value="">Alla statusar</option>{Object.entries(issueStatusLabel).map(([value, label]) => <option value={value} key={value}>{label}</option>)}</select></label>
          </div>
        </div>
      </section>}
      {showObjects && <ModelObjectBrowser items={[...entityLookup.current].map(([entityId, value]) => ({ entityId, ...value.object, globalId: value.object.globalId ?? value.object.id }))} onFocus={focusObject} />}
      {selected && <aside className="wb-model-selection"><span className="wb-eyebrow">VALT OBJEKT</span><strong>{selected.object.name}</strong><span>{selected.object.type}</span><code>{selected.object.globalId ?? selected.object.id}</code><ObjectProperties properties={selected.object.properties} /><button onClick={() => setHidden(new Set([...entityLookup.current.keys()].filter(id => id !== selected.entityId)))}>Isolera objekt</button><small>Klickad plats sparas när du registrerar ett problem.</small></aside>}
      {walkMode === 'orbit' && <div className="wb-model-navigation"><Move3D size={13} />Dra för att rotera · scrolla för att zooma</div>}
    </div>
    <footer className="wb-viewport-footer"><span>{loaded.current.size} modeller · {objectCount} objekt · {[...loaded.current.values()].map(entry => `${entry.source.name} (${entry.source.discipline || "Ej angiven"})`).join(", ")}{[...loaded.current.values()].some(entry => entry.manifest.demo) ? ' · Demomodell' : ''}</span><span>{selected ? `${selected.point.map(value => value.toFixed(2)).join(' · ')} m` : 'Välj ett objekt för plats och information'}</span></footer>
  </section>
}
