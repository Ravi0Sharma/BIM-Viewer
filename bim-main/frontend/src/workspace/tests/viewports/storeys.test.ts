import { describe, expect, it } from 'vitest'
import { storeyKey, encodeStoreys, decodeStoreys } from '../../viewports/storeys'

describe('revision-bound storey selection', () => {
  it('keeps equal IFC identifiers separate across revisions and generations', () => {
    const a = storeyKey('architecture', 'g1', 'same-guid')
    const b = storeyKey('ventilation', 'g1', 'same-guid')
    const next = storeyKey('architecture', 'g2', 'same-guid')
    expect(new Set(decodeStoreys(encodeStoreys([a, b, next, a]))).size).toBe(3)
  })
  it('rejects malformed or untyped saved filters without crashing the viewer', () => {
    for (const value of ['levels:{', 'levels:null', 'levels:[1]', 'legacy-guid']) expect(decodeStoreys(value)).toEqual([])
  })
})
