import type { ModelObject } from './types'
import type { LoadWork } from './loadWork'

/** Identical RTC origins let xeokit batch nearby objects into a few VBO layers.
 * Keep original doubles separately: rendering quantization must not alter picks.
 * Convert large arrays in cooperative passes, as well as yielding between objects.
 */
export async function prepareMeshGeometry(object: ModelObject, work: LoadWork) {
  const input = object.positions!; const inputIndices = object.indices!
  const positions = new Float64Array(input.length)
  const relativePositions = new Float64Array(input.length)
  const indices = input.length / 3 <= 65536 ? new Uint16Array(inputIndices.length) : new Uint32Array(inputIndices.length)
  const origin = [0, 1, 2].map(axis => Math.floor(input[axis] / 100) * 100)
  for (let start = 0; start < input.length; start += 8192) {
    const pause = work.checkpoint(); if (pause) await pause
    for (let i = start, end = Math.min(start + 8192, input.length); i < end; i++) {
      positions[i] = input[i]; relativePositions[i] = input[i] - origin[i % 3]
    }
  }
  for (let start = 0; start < inputIndices.length; start += 8192) {
    const pause = work.checkpoint(); if (pause) await pause
    indices.set(inputIndices.slice(start, start + 8192), start)
  }
  const normals = object.normals ?? []
  object.positions = positions; object.indices = indices; delete object.normals
  return { positions: relativePositions, indices, normals, origin }
}
