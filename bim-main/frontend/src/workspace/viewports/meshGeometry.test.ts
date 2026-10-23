import { describe, expect, it } from 'vitest'
import { prepareMeshGeometry } from './meshGeometry'
import { intersectSurface } from './picking'
import type { ModelObject } from './types'

function triangle(x: number, z: number): ModelObject {
  return { id: 'floor', name: 'Floor', type: 'IfcSlab', positions: [x, 3.123456789, z, x, 3.123456789, z + 2, x + 2, 3.123456789, z], indices: [0, 1, 2], normals: [0, 1, 0, 0, 1, 0, 0, 1, 0] }
}

describe('batched mesh geometry', () => {
  it('shares identical RTC origins within a cell, including large engineering coordinates', () => {
    const first = prepareMeshGeometry(triangle(6580201.123456789, -162698.2))
    const nearby = prepareMeshGeometry(triangle(6580298.3, -162601.4))
    expect(first.origin).toEqual(nearby.origin)
    expect(first.origin).toEqual([6580200, 0, -162700])
  })

  it('keeps original double precision triangles and reconstructs rendering coordinates across cell boundaries', () => {
    for (const x of [6580199.99, 6580200.01, -100.01, -99.99]) {
      const object = triangle(x, 162600.123456789)
      const original = [...object.positions!]
      const geometry = prepareMeshGeometry(object)
      expect(object.positions).toBeInstanceOf(Float64Array)
      expect(Array.from(object.positions!)).toEqual(original)
      expect(Array.from(geometry.positions, (value, index) => value + geometry.origin[index % 3])).toEqual(original)
      const hit = intersectSurface(object.positions!, object.indices!, [x + .5, 4, 162600.623456789], [0, -1, 0])
      expect(hit?.point).toEqual([x + .5, 3.123456789, 162600.623456789])
      expect(object.normals).toBeUndefined()
      expect(geometry.normals).toHaveLength(9)
      expect(object.indices).toBe(geometry.indices)
    }
  })

  it('keeps indices beyond 16 bits without truncation', () => {
    const object = triangle(0, 0)
    object.positions = new Array(65537 * 3).fill(0); object.indices = [0, 65535, 65536]
    const geometry = prepareMeshGeometry(object)
    expect(geometry.indices).toBeInstanceOf(Uint32Array)
    expect(Array.from(geometry.indices)).toEqual([0, 65535, 65536])
    expect(prepareMeshGeometry(triangle(0, 0)).indices).toBeInstanceOf(Uint16Array)
  })
})
