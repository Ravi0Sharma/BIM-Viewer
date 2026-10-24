import { describe, expect, it } from 'vitest'
import { prepareMeshGeometry } from '../../viewports/meshGeometry'
import { LoadWork } from '../../viewports/loadWork'
import { intersectSurface } from '../../viewports/picking'
import type { ModelObject } from '../../viewports/types'

function triangle(x: number, z: number): ModelObject {
  return { id: 'floor', name: 'Floor', type: 'IfcSlab', positions: [x, 3.123456789, z, x, 3.123456789, z + 2, x + 2, 3.123456789, z], indices: [0, 1, 2], normals: [0, 1, 0, 0, 1, 0, 0, 1, 0] }
}
const work = () => new LoadWork(new AbortController().signal)

describe('batched mesh geometry', () => {
  it('preserves coordinates, normals and 32-bit indices when preparation yields', async () => {
    const object = triangle(6580201.123456789, -162698.2)
    object.positions = Array.from({ length: 65537 * 3 }, (_, i) => object.positions![i % 9])
    object.indices = Array.from({ length: 32769 }, (_, i) => i === 32768 ? 65536 : i)
    const original = structuredClone(object)
    const result = await prepareMeshGeometry(object, work())
    expect(Array.from(result.positions, (value, index) => value + result.origin[index % 3])).toEqual(original.positions)
    expect(Array.from(object.positions!)).toEqual(original.positions)
    expect(Array.from(object.indices!)).toEqual(original.indices)
    expect(result.indices).toBeInstanceOf(Uint32Array)
    expect(result.normals).toEqual(original.normals)
    expect(object.normals).toBeUndefined()
  })
  it('shares identical RTC origins within a cell, including large engineering coordinates', async () => {
    const first = await prepareMeshGeometry(triangle(6580201.123456789, -162698.2), work())
    const nearby = await prepareMeshGeometry(triangle(6580298.3, -162601.4), work())
    expect(first.origin).toEqual(nearby.origin)
    expect(first.origin).toEqual([6580200, 0, -162700])
  })

  it('keeps original double precision triangles and reconstructs rendering coordinates across cell boundaries', async () => {
    for (const x of [6580199.99, 6580200.01, -100.01, -99.99]) {
      const object = triangle(x, 162600.123456789)
      const original = [...object.positions!]
      const geometry = await prepareMeshGeometry(object, work())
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

  it('keeps indices beyond 16 bits without truncation', async () => {
    const object = triangle(0, 0)
    object.positions = new Array(65537 * 3).fill(0); object.indices = [0, 65535, 65536]
    const geometry = await prepareMeshGeometry(object, work())
    expect(geometry.indices).toBeInstanceOf(Uint32Array)
    expect(Array.from(geometry.indices)).toEqual([0, 65535, 65536])
    expect((await prepareMeshGeometry(triangle(0, 0), work())).indices).toBeInstanceOf(Uint16Array)
  })
})
