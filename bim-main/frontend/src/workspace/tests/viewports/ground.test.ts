import { describe, expect, it } from 'vitest'
import { groundIndex, moveOnGround, type GroundMesh } from '../../viewports/ground'
import { EYE_HEIGHT, walkStep, type WalkPose } from '../../viewports/walk'

function tread(x0: number, x1: number, y: number, previous = y): GroundMesh {
  const positions = [x0, y, -1, x0, y, 1, x1, y, 1, x1, y, -1, x0, previous, -1, x0, previous, 1]
  return { bounds: [x0, Math.min(y, previous), -1, x1, Math.max(y, previous), 1], visible: () => true,
    geometry: () => ({ positions, indices: [0, 1, 2, 0, 2, 3, 4, 5, 1, 4, 1, 0] }) }
}
const pose = (x: number, floor = 0): WalkPose => ({ eye: [x, floor + EYE_HEIGHT, 0], yaw: Math.PI / 2, pitch: 0 })

describe('grounded stair walking', () => {
  it('walks up and back down a whole flight and landing at different frame rates', () => {
    const meshes = [tread(-2, 0, 0), ...Array.from({ length: 10 }, (_, i) => tread(i * .28, (i + 1) * .28, (i + 1) * .18, i * .18)), tread(2.8, 5, 1.8)]
    for (const fps of [30, 60, 120]) {
      const support = groundIndex(meshes); let current = pose(-.5)
      for (let i = 0; i < fps * 3; i++) current = moveOnGround(current, walkStep(current, 0, 1, 1 / fps, 1.4), support)
      expect(current.eye[0]).toBeCloseTo(3.7); expect(current.eye[1]).toBeCloseTo(1.8 + EYE_HEIGHT)
      for (let i = 0; i < fps * 3; i++) current = moveOnGround(current, walkStep(current, 0, -1, 1 / fps, 1.4), support)
      expect(current.eye[0]).toBeCloseTo(-.5); expect(current.eye[1]).toBeCloseTo(EYE_HEIGHT)
    }
  })
  it('blocks high risers even when a continuous slab exists underneath', () => {
    for (const height of [.5, 2.5]) {
      const support = groundIndex([tread(-2, 3, 0), tread(0, 1, height, 0)])
      const result = moveOnGround(pose(-.1), pose(.2), support)
      expect(result.eye[0]).toBeLessThan(0); expect(result.eye[1]).toBe(EYE_HEIGHT)
    }
  })
  it('stops at open edges, hidden landings and large drops', () => {
    for (const extra of [[], [{ ...tread(0, 2, .18, 0), visible: () => false }], [tread(0, 2, -.6)]]) {
      const support = groundIndex([tread(-2, 0, 0), ...extra])
      expect(moveOnGround(pose(-.1), pose(.2), support).eye[0]).toBeLessThanOrEqual(1e-6)
    }
  })
  it('follows ramps and rejects downward-facing support', () => {
    const positions = [0, 0, -1, 0, 0, 1, 2, 1, 1, 2, 1, -1]
    const ramp: GroundMesh = { bounds: [0, 0, -1, 2, 1, 1], visible: () => true, geometry: () => ({ positions, indices: [0, 1, 2, 0, 2, 3] }) }
    const result = moveOnGround(pose(0), pose(1), groundIndex([ramp]))
    expect(result.eye[1]).toBeCloseTo(.5 + EYE_HEIGHT)
    expect(groundIndex([{ ...ramp, geometry: () => ({ positions, indices: [2, 1, 0, 3, 2, 0] }) }])(1, 0, .5)).toBeNull()
  })
  it('uses bounded spatial buckets at large origins without reading distant meshes', () => {
    let reads = 0
    const remote = Array.from({ length: 1000 }, (_, i) => ({ ...tread(1e6 + i * 3, 1e6 + i * 3 + 1, 0), geometry: () => { reads++; return null } }))
    expect(groundIndex([...remote, tread(-1, 1, 0)])(0, 0, 0)).toBe(0)
    expect(reads).toBe(0)
    expect(groundIndex([tread(1e6, 1e6 + 1, 0)])(1e6 + .5, 0, 0)).toBe(0)
  })
})
