import { describe, expect, it } from 'vitest'
import { planNavigationPoint } from '../../viewports/WalkMap'
import { planPoint } from '../../viewports/walk'
import type { PlanImage } from '../../viewports/planImage'

const image: PlanImage = { url: '', width: 200, height: 400, bounds: [1e6, -80, 1e6 + 20, -40] }

describe('model plan navigation', () => {
  it('maps contained image pixels back to world metres without adding eye height', () => {
    const point = planNavigationPoint(image, 14.2, [250, 100], [112.5, 75])!
    expect(point).toEqual([1e6 + 5, 14.2, -50])
    expect(planPoint(image.bounds, point)).toEqual([25, 75])
  })
  it('rejects empty side margins caused by the compact map height limit', () => {
    expect(planNavigationPoint(image, 0, [250, 100], [99, 50])).toBeNull()
    expect(planNavigationPoint(image, 0, [250, 100], [151, 50])).toBeNull()
    expect(planNavigationPoint(image, 0, [250, 100], [100, 0])).toEqual([1e6, 0, -80])
    expect(planNavigationPoint(image, 0, [250, 100], [150, 100])).toEqual([1e6 + 20, 0, -40])
  })
  it('rejects top margins and supports keyboard positions in the image coordinate space', () => {
    const wide = { ...image, width: 400, height: 200 }
    expect(planNavigationPoint(wide, 3, [100, 100], [50, 24])).toBeNull()
    expect(planNavigationPoint(wide, 3, [400, 200], [320, 40])).toEqual([1e6 + 16, 3, -72])
  })
  it('does not emit invalid positions from unavailable bounds or layout', () => {
    expect(planNavigationPoint(image, NaN, [200, 400], [100, 200])).toBeNull()
    expect(planNavigationPoint(image, 0, [0, 400], [0, 200])).toBeNull()
    expect(planNavigationPoint(image, 0, [200, 400], [NaN, 200])).toBeNull()
    expect(planNavigationPoint({ ...image, bounds: [0, 0, 0, 1] }, 0, [200, 400], [100, 200])).toBeNull()
  })
})
