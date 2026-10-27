import { meshObjects } from '@app/workspace/viewports/meshStream.ts'
import { LoadWork } from '@app/workspace/viewports/loadWork.ts'

/** Per-object lossless typed-buffer experiment; does not change production transport. */
export async function auditFormat(blob) {
  const work = new LoadWork(new AbortController().signal)
  const result = { originalBytes: blob.size, objects: 0, jsonObjectBytes: 0, packedObjectBytes: 0, geometryBytes: 0, uniqueGeometryBytes: 0, uniqueGeometries: 0, translatedObjects: 0, reusedObjects: 0, jsonDecodeMs: 0, packedEncodeMs: 0, packedDecodeMs: 0, fingerprintMs: 0, parity: true }
  const unique = new Set(), encoder = new TextEncoder()
  const start = performance.now()
  for await (const object of meshObjects(new Response(blob.stream()), work.signal, work)) {
    if (!object.positions?.length || !object.indices?.length) continue
    const json = JSON.stringify(object)
    result.jsonObjectBytes += encoder.encode(json).byteLength
    let clock = performance.now()
    const decodedJson = JSON.parse(json)
    result.jsonDecodeMs += performance.now() - clock
    clock = performance.now()
    const { positions, indices, normals = [], ...metadata } = object
    const positionBytes = positions.length * 8, indexBytes = indices.length * 4
    const normalOffset = Math.ceil((positionBytes + indexBytes) / 8) * 8
    const buffer = new ArrayBuffer(normalOffset + normals.length * 8)
    new Float64Array(buffer, 0, positions.length).set(positions)
    new Uint32Array(buffer, positionBytes, indices.length).set(indices)
    new Float64Array(buffer, normalOffset, normals.length).set(normals)
    const header = JSON.stringify({ metadata, positions: positions.length, indices: indices.length, normals: normals.length, normalOffset })
    result.packedEncodeMs += performance.now() - clock
    result.packedObjectBytes += buffer.byteLength + encoder.encode(header).byteLength + 4
    clock = performance.now()
    const parsed = JSON.parse(header)
    const decoded = { ...parsed.metadata, positions: new Float64Array(buffer, 0, parsed.positions), indices: new Uint32Array(buffer, parsed.positions * 8, parsed.indices), normals: new Float64Array(buffer, parsed.normalOffset, parsed.normals) }
    result.packedDecodeMs += performance.now() - clock
    for (const key of ['positions', 'indices', 'normals']) {
      const original = decodedJson[key] ?? []
      if (original.length !== decoded[key].length || original.some((value, index) => !Object.is(value, decoded[key][index]))) result.parity = false
    }
    if (JSON.stringify(parsed.metadata) !== JSON.stringify(metadata)) result.parity = false
    // Translation-only reuse; fall back to world coordinates unless reconstruction is exact.
    clock = performance.now()
    let origin = positions.slice(0, 3)
    const relative = Float64Array.from(positions, (value, index) => value - origin[index % 3])
    if (positions.some((value, index) => !Object.is(value, relative[index] + origin[index % 3]))) {
      relative.set(positions); origin = [0, 0, 0]
    } else result.translatedObjects++
    const fingerprint = new Uint8Array(24 + buffer.byteLength)
    new Float64Array(fingerprint.buffer, 0, 3).set([positions.length, indices.length, normals.length])
    fingerprint.set(new Uint8Array(buffer), 24)
    new Float64Array(fingerprint.buffer, 24, positions.length).set(relative)
    const hash = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', fingerprint)), byte => byte.toString(16).padStart(2, '0')).join('')
    if (!unique.has(hash)) { unique.add(hash); result.uniqueGeometryBytes += buffer.byteLength }
    else result.reusedObjects++
    result.geometryBytes += buffer.byteLength
    result.fingerprintMs += performance.now() - clock
    result.objects++
    const pause = work.checkpoint(); if (pause) await pause
  }
  result.uniqueGeometries = unique.size
  result.auditWallMs = performance.now() - start
  result.reuseGeometryBytesWithReferences = result.uniqueGeometryBytes + result.objects * (32 + 24)
  result.conditions = ['Per-object Float64 positions/normals and Uint32 indices, metadata JSON and alignment/header included. No network/compression or binary production loader.', 'Decode compares JSON.parse with JSON header plus typed views of an existing buffer; excludes transport, geometry preparation and GPU work. Encode and parity checks separate.', 'SHA-256 reuse candidates preserve topology, normals and exactly reversible translation. Different materials remain per-object metadata. No rotation/scale matching or SDK instancing tested. Reference estimate: 32-byte hash + 24-byte translation per object.', 'No speedup claim: instrumented microexperiment, not app end-to-end.']
  return result
}
