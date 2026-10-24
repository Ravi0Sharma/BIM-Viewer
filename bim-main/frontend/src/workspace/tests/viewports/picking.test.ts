import { describe, expect, it } from 'vitest'
import { intersectTriangles } from '../../viewports/picking'

describe('exact issue position', () => {
  it('refines a triangle at a large engineering origin without rebasing the location', () => {
    const positions = [1_000_000, 2, 0, 1_000_004, 2, 0, 1_000_000, 2, 4]
    expect(intersectTriangles(positions, [0, 1, 2], [1_000_001, 8, 1], [0, -1, 0])).toEqual([1_000_001, 2, 1])
  })
  it('ignores a clipped front triangle and selects the surviving surface', () => {
    const positions = [0, 4, 0, 4, 4, 0, 0, 4, 4, 0, 2, 0, 4, 2, 0, 0, 2, 4]
    expect(intersectTriangles(positions, [0, 1, 2, 3, 4, 5], [1, 8, 1], [0, -1, 0], [{ pos: [0, 3, 0], dir: [0, -1, 0] }])).toEqual([1, 2, 1])
  })
  it('returns no location for a miss instead of a guessed point', () => {
    expect(intersectTriangles([0, 0, 0, 1, 0, 0, 0, 0, 1], [0, 1, 2], [4, 1, 4], [0, -1, 0])).toBeNull()
  })
})
