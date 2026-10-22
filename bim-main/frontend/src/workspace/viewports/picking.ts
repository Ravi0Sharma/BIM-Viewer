import type { Point3 } from './types'

/** Refine xeokit's GPU entity pick against its triangles using double precision.
 * SDK 2.6.114's GPU depth pick does not honour pickSurfacePrecision. Refinement
 * also rejects triangles removed by the active xeokit clipping planes.
 */
export type SurfaceHit = { point: Point3; normal: Point3; distance: number }
export function intersectSurface(positions: ArrayLike<number>, indices: ArrayLike<number>, origin: number[], direction: number[], planes: { pos: number[]; dir: number[] }[] = [], minNormalY = -1): SurfaceHit | null {
  let nearest = Infinity; let result: SurfaceHit | null = null
  for (let index = 0; index < indices.length; index += 3) {
    const a = indices[index] * 3; const b = indices[index + 1] * 3; const c = indices[index + 2] * 3
    const ex = positions[b] - positions[a]; const ey = positions[b + 1] - positions[a + 1]; const ez = positions[b + 2] - positions[a + 2]
    const fx = positions[c] - positions[a]; const fy = positions[c + 1] - positions[a + 1]; const fz = positions[c + 2] - positions[a + 2]
    const px = direction[1] * fz - direction[2] * fy; const py = direction[2] * fx - direction[0] * fz; const pz = direction[0] * fy - direction[1] * fx
    const determinant = ex * px + ey * py + ez * pz
    if (Math.abs(determinant) < 1e-12) continue
    const inv = 1 / determinant; const tx = origin[0] - positions[a]; const ty = origin[1] - positions[a + 1]; const tz = origin[2] - positions[a + 2]
    const u = (tx * px + ty * py + tz * pz) * inv
    if (u < -1e-9 || u > 1 + 1e-9) continue
    const qx = ty * ez - tz * ey; const qy = tz * ex - tx * ez; const qz = tx * ey - ty * ex
    const v = (direction[0] * qx + direction[1] * qy + direction[2] * qz) * inv
    if (v < -1e-9 || u + v > 1 + 1e-9) continue
    const t = (fx * qx + fy * qy + fz * qz) * inv
    if (t < 0 || t >= nearest) continue
    const point = [origin[0] + t * direction[0], origin[1] + t * direction[1], origin[2] + t * direction[2]] as Point3
    if (planes.some(plane => plane.dir.reduce((sum, value, axis) => sum + value * (point[axis] - plane.pos[axis]), 0) < -1e-6)) continue
    const normal = [ey * fz - ez * fy, ez * fx - ex * fz, ex * fy - ey * fx] as Point3
    const length = Math.hypot(...normal)
    if (!length || normal[1] / length < minNormalY) continue
    nearest = t; result = { point, normal: normal.map(value => value / length) as Point3, distance: t }
  }
  return result
}

export function intersectTriangles(...args: Parameters<typeof intersectSurface>): Point3 | null {
  return intersectSurface(...args)?.point ?? null
}
