import { describe, expect, it } from 'vitest'
import { cameraPose, planPoint, saveCamera, startSurface, walkStep } from '../../viewports/walk'
import { intersectSurface } from '../../viewports/picking'

describe('walking in model metres', () => {
  it('keeps height and speed across FPS, pitch and diagonal input', () => {
    for (const fps of [30, 60, 120]) for (const diagonal of [false, true]) {
      let pose = { eye: [1e6, 21.65, -1e6] as [number, number, number], yaw: 1, pitch: 1.2 }
      for (let i = 0; i < fps; i++) pose = walkStep(pose, Number(diagonal), 1, 1 / fps, 1.4)
      expect(pose.eye[1]).toBe(21.65)
      expect(Math.hypot(pose.eye[0] - 1e6, pose.eye[2] + 1e6)).toBeCloseTo(1.4, 7)
    }
  })
  it('caps a resumed frame rather than jumping across the building', () => {
    expect(walkStep({ eye: [0, 2, 0], yaw: 0, pitch: 0 }, 0, 1, 30, 1.4).eye).toEqual([0, 2, -.06999999999999999])
  })
  it('requires an upward floor and preserves the point-only picking API', () => {
    const hit = intersectSurface([1e6, 20, 0, 1e6, 20, 4, 1e6 + 4, 20, 0], [0, 1, 2], [1e6 + 1, 30, 1], [0, -1, 0])!
    expect(hit.point).toEqual([1e6 + 1, 20, 1]); expect(hit.normal).toEqual([0, 1, 0])
    expect(startSurface('IfcSlab', hit)).toBe('confirm')
    for (const type of ['IfcWall', 'IfcSpace', 'IfcFurnishingElement', 'IfcRoof']) expect(startSurface(type, hit)).toBe('reject')
    expect(startSurface('IfcBuildingElementProxy', hit)).toBe('confirm')
    expect(startSurface('IfcSlab', { ...hit, normal: [0, -1, 0] })).toBe('reject')
    expect(startSurface('IfcSlab', { ...hit, normal: [1, 0, 0] })).toBe('reject')
  })
  it('maps large world coordinates with the same aspect-independent extents', () => {
    expect(planPoint([1e6 - 10, -20, 1e6 + 10, 20], [1e6, 34, 0])).toEqual([50, 50])
    expect(planPoint([0, 0, 10, 20], [10, 0, 20])).toEqual([100, 100])
    expect(cameraPose({ eye: [0, 2, 0], look: [1, 2, 0] }).yaw).toBeCloseTo(Math.PI / 2)
  })
  it('copies camera arrays instead of retaining mutable SDK vectors', () => {
    const camera = { eye: [1, 2, 3], look: [4, 5, 6], up: [0, 1, 0], projection: 'perspective', perspective: {}, ortho: {}, frustum: {}, customProjection: { matrix: [1, 2] } }
    const saved = saveCamera(camera as never); camera.eye[0] = 999; camera.customProjection.matrix[0] = 999
    expect(saved.eye).toEqual([1, 2, 3]); expect(saved.custom).toEqual([1, 2])
  })
})
