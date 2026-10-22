import { SectionPlane, type Viewer } from '@xeokit/xeokit-sdk'
import { restoreCamera, saveCamera } from './walk'
import type { Point3 } from './types'

export type PlanImage = { url: string; bounds: [number, number, number, number]; width: number; height: number }
/** Synchronous transaction: no paint/tick may see the temporary plan camera. */
export function capturePlan(viewer: Viewer, candidates: { id: string; type: string }[], floor: Point3): PlanImage {
  // Keep real wall tops: clipping them horizontally would remove every visible
  // wall face in a top-down view (SDK section caps are asynchronous).
  const objectIds = candidates.filter(({ id, type }) => {
    const object = viewer.scene.objects[id]; if (!object || /^Ifc(Space|OpeningElement|Roof)$/i.test(type)) return false
    const bounds = object.aabb
    if (/^Ifc(Slab|Covering)$/i.test(type) && bounds[1] > floor[1] + .2) return false
    return bounds[1] <= floor[1] + 1.2 && bounds[4] >= floor[1] - .15
  }).map(object => object.id)
  if (!objectIds.length) throw new Error('Det finns ingen läsbar geometri för planen.')
  const scene = viewer.scene; const camera = viewer.camera
  const canvas = (scene.canvas as typeof scene.canvas & { canvas: HTMLCanvasElement }).canvas
  const aabb = Array.from(scene.getAABB(objectIds))
  if (!aabb.every(Number.isFinite) || aabb[3] <= aabb[0] || aabb[5] <= aabb[2]) throw new Error('Planens utbredning saknas.')
  const padding = Math.max(aabb[3] - aabb[0], aabb[5] - aabb[2]) * .04
  const bounds: PlanImage['bounds'] = [aabb[0] - padding, aabb[2] - padding, aabb[3] + padding, aabb[5] + padding]
  const dx = bounds[2] - bounds[0]; const dz = bounds[3] - bounds[1]
  const ratio = 640 / Math.max(dx, dz); const width = Math.max(1, Math.round(dx * ratio)); const height = Math.max(1, Math.round(dz * ratio))
  const savedCamera = saveCamera(camera); const backing = [canvas.width, canvas.height]
  const visibility = Object.values(scene.objects).map(object => [object, object.visible] as const)
  const planes = Object.values(scene.sectionPlanes).map(plane => [plane, plane.active] as const)
  const wanted = new Set(objectIds); const temporary: SectionPlane[] = []
  try {
    for (const [object] of visibility) object.visible = wanted.has(String(object.id))
    for (const [plane] of planes) plane.active = false
    temporary.push(new SectionPlane(scene, { pos: [floor[0], floor[1] - .15, floor[2]], dir: [0, 1, 0] }))
    const center = [(bounds[0] + bounds[2]) / 2, floor[1], (bounds[1] + bounds[3]) / 2]
    const altitude = Math.max(aabb[4] - floor[1], 1) + 10
    camera.eye = [center[0], floor[1] + altitude, center[2]]; camera.look = center; camera.up = [0, 0, -1]
    const near = .1; const far = altitude + 10
    camera.customProjection.matrix = [2 / dx, 0, 0, 0, 0, 2 / dz, 0, 0, 0, 0, -2 / (far - near), 0, 0, 0, -(far + near) / (far - near), 1]
    camera.projection = 'customProjection'
    // No plugin lifecycle callbacks: HTML pins are not part of the GL image.
    const url = viewer.getSnapshot({ width, height, format: 'png', includeGizmos: true })
    return { url, bounds, width, height }
  } finally {
    temporary.forEach(plane => plane.destroy())
    for (const [object, visible] of visibility) object.visible = visible
    for (const [plane, active] of planes) plane.active = active
    restoreCamera(camera, savedCamera)
    canvas.width = backing[0]; canvas.height = backing[1]
    viewer.endSnapshot(); scene.render(true)
  }
}
