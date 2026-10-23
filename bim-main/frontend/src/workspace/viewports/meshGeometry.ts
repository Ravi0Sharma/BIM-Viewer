import type { ModelObject } from './types'

/** Identical RTC origins let xeokit batch nearby objects into a few VBO layers.
 * Keep original doubles separately: rendering quantization must not alter picks.
 */
export function prepareMeshGeometry(object: ModelObject) {
  const positions = Float64Array.from(object.positions!)
  const indices = positions.length / 3 <= 65536 ? Uint16Array.from(object.indices!) : Uint32Array.from(object.indices!)
  const origin = [0, 1, 2].map(axis => Math.floor(positions[axis] / 100) * 100)
  const relativePositions = positions.map((value, index) => value - origin[index % 3])
  const normals = object.normals ?? []
  object.positions = positions; object.indices = indices
  delete object.normals
  return { positions: relativePositions, indices, normals, origin }
}
