import type { Camera, Viewer } from '@xeokit/xeokit-sdk'
import type { Point3 } from './types'
import type { SurfaceHit } from './picking'

export const EYE_HEIGHT = 1.65
export function planPoint(bounds: [number, number, number, number], point: number[]): [number, number] {
  return [(point[0] - bounds[0]) / (bounds[2] - bounds[0]) * 100, (point[2] - bounds[1]) / (bounds[3] - bounds[1]) * 100]
}
export type WalkPose = { eye: Point3; yaw: number; pitch: number }
export function cameraPose(camera: Pick<Camera, 'eye' | 'look'>): WalkPose {
  const direction = camera.look.map((value, axis) => value - camera.eye[axis])
  return { eye: Array.from(camera.eye) as Point3, yaw: Math.atan2(direction[0], -direction[2]), pitch: Math.atan2(direction[1], Math.hypot(direction[0], direction[2])) }
}
export function walkStep(pose: WalkPose, sideways: number, forward: number, seconds: number, speed: number): WalkPose {
  const length = Math.max(1, Math.hypot(sideways, forward)); const distance = Math.min(.05, Math.max(0, seconds)) * speed / length
  return { ...pose, eye: [pose.eye[0] + (Math.cos(pose.yaw) * sideways + Math.sin(pose.yaw) * forward) * distance,
    pose.eye[1], pose.eye[2] + (Math.sin(pose.yaw) * sideways - Math.cos(pose.yaw) * forward) * distance] }
}
export function applyPose(camera: Camera, pose: WalkPose) {
  camera.eye = [...pose.eye]
  camera.look = [pose.eye[0] + Math.sin(pose.yaw) * Math.cos(pose.pitch), pose.eye[1] + Math.sin(pose.pitch), pose.eye[2] - Math.cos(pose.yaw) * Math.cos(pose.pitch)]
  camera.up = [0, 1, 0]
}
export function startSurface(type: string, hit: SurfaceHit): 'confirm' | 'reject' {
  if (!hit.point.every(Number.isFinite) || hit.normal[1] < Math.cos(Math.PI / 12)) return 'reject'
  // IFC class alone cannot distinguish a floor from a roof/ceiling covering.
  if (/^Ifc(Slab|Covering|Stair|StairFlight|Ramp|RampFlight|BuildingElementProxy|BuildingElement|Proxy)$|^Objekt$/i.test(type)) return 'confirm'
  return 'reject'
}

/** CameraMemento in SDK 2.6.114 does not restore all projection parameters. */
export function saveCamera(camera: Camera) {
  return { eye: Array.from(camera.eye), look: Array.from(camera.look), up: Array.from(camera.up), projection: camera.projection,
    perspective: { fov: camera.perspective.fov, fovAxis: camera.perspective.fovAxis, near: camera.perspective.near, far: camera.perspective.far },
    ortho: { scale: camera.ortho.scale, near: camera.ortho.near, far: camera.ortho.far },
    frustum: { left: camera.frustum.left, right: camera.frustum.right, top: camera.frustum.top, bottom: camera.frustum.bottom, near: camera.frustum.near, far: camera.frustum.far },
    custom: Array.from(camera.customProjection.matrix) }
}
export function restoreCamera(camera: Camera, saved: ReturnType<typeof saveCamera>) {
  Object.assign(camera.perspective, saved.perspective); Object.assign(camera.ortho, saved.ortho); Object.assign(camera.frustum, saved.frustum)
  camera.customProjection.matrix = [...saved.custom]
  camera.eye = [...saved.eye]; camera.look = [...saved.look]; camera.up = [...saved.up]; camera.projection = saved.projection
}

/** Release while SDK keyup handlers are still enabled, before relinquishing input. */
export function releaseSdkKeys(viewer: Viewer) {
  const input = viewer.scene.input
  input.keyDown.forEach((down, code) => {
    if (down) (viewer.scene.canvas as typeof viewer.scene.canvas & { canvas: HTMLCanvasElement }).canvas.dispatchEvent(new KeyboardEvent('keyup', { keyCode: code, which: code, bubbles: true }))
  })
  input.keyDown = []
  input.setKeyboardEnabled(false)
  // Public pointer setter also clears pending mouse inertia.
  const pointerEnabled = viewer.cameraControl.pointerEnabled
  viewer.cameraControl.pointerEnabled = false; viewer.cameraControl.pointerEnabled = pointerEnabled
}
