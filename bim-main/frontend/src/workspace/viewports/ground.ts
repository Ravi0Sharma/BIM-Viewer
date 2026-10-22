import { intersectSurface } from './picking'
import { EYE_HEIGHT, type WalkPose } from './walk'

export const MAX_STEP_UP = .28
export const MAX_STEP_DOWN = .35
const CELL = 2
export type GroundMesh = {
  bounds: number[]
  visible: () => boolean
  geometry: () => { positions: ArrayLike<number>; indices: ArrayLike<number> } | null
}
/** Index bounds, never duplicate model vertices. Very large slabs stay global. */
export function groundIndex(meshes: GroundMesh[]) {
  const cells = new Map<string, GroundMesh[]>(); const large: GroundMesh[] = []
  for (const mesh of meshes) {
    const b = mesh.bounds
    if (b.length !== 6 || !b.every(Number.isFinite)) continue
    const x0 = Math.floor(b[0] / CELL); const x1 = Math.floor(b[3] / CELL)
    const z0 = Math.floor(b[2] / CELL); const z1 = Math.floor(b[5] / CELL)
    if ((x1 - x0 + 1) * (z1 - z0 + 1) > 4096) { large.push(mesh); continue }
    for (let x = x0; x <= x1; x++) for (let z = z0; z <= z1; z++) {
      const key = `${x}:${z}`; const bucket = cells.get(key)
      if (bucket) bucket.push(mesh); else cells.set(key, [mesh])
    }
  }
  return (x: number, z: number, footY: number, from?: number[]): number | null => {
    let height: number | null = null
    const candidates = cells.get(`${Math.floor(x / CELL)}:${Math.floor(z / CELL)}`) ?? []
    for (const mesh of [...candidates, ...large]) {
      const b = mesh.bounds
      if (!mesh.visible() || x < b[0] - 1e-6 || x > b[3] + 1e-6 || z < b[2] - 1e-6 || z > b[5] + 1e-6 || b[1] > footY + EYE_HEIGHT || b[4] < footY - MAX_STEP_DOWN) continue
      const geometry = mesh.geometry(); if (!geometry) continue
      if (from && b[4] > footY + MAX_STEP_UP) {
        const dx = x - from[0]; const dz = z - from[2]; const length = Math.hypot(dx, dz)
        if (length > 1e-6) {
          const obstruction = intersectSurface(geometry.positions, geometry.indices, [from[0], footY + MAX_STEP_UP + 1e-5, from[2]], [dx / length, 0, dz / length])
          if (obstruction && obstruction.distance > 1e-6 && obstruction.distance <= length + 1e-6) return null
        }
      }
      const hit = intersectSurface(geometry.positions, geometry.indices, [x, footY + EYE_HEIGHT + 1e-6, z], [0, -1, 0], [], Math.cos(Math.PI / 4))
      if (!hit || hit.point[1] < footY - MAX_STEP_DOWN - 1e-6) continue
      if (hit.point[1] > footY + MAX_STEP_UP + 1e-6) return null
      if (height === null || hit.point[1] > height) height = hit.point[1]
    }
    return height
  }
}

export function moveOnGround(from: WalkPose, target: WalkPose, support: ReturnType<typeof groundIndex>): WalkPose {
  const dx = target.eye[0] - from.eye[0]; const dz = target.eye[2] - from.eye[2]
  const steps = Math.max(1, Math.ceil(Math.hypot(dx, dz) / .04))
  let eye = [...from.eye] as WalkPose['eye']
  for (let step = 1; step <= steps; step++) {
    const x = from.eye[0] + dx * step / steps; const z = from.eye[2] + dz * step / steps
    const y = support(x, z, eye[1] - EYE_HEIGHT, eye)
    if (y === null) break
    eye = [x, y + EYE_HEIGHT, z]
  }
  return { ...target, eye }
}
