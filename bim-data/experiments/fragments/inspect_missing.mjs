import { openSync, readSync, closeSync, readFileSync, writeFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { resolve } from 'node:path'
import * as WEBIFC from 'web-ifc'
import * as THREE from 'three'
import { IfcImporter, GeomsFbUtils } from '@thatopen/fragments'

// Narrow diagnostic: parse once; triangulate only the seven missing wall IDs.
const expected = JSON.parse(readFileSync(resolve('.runtime/fragments/expected.json')))
const source = expected.models.find(model => model.key === 'sixty5-arc')
const ids = [326744, 320954, 322884, 325788, 114012, 5752815, 5801642]
const importer = new IfcImporter()
const api = new WEBIFC.IfcAPI()
api.SetWasmPath(fileURLToPath(new URL('./node_modules/web-ifc/', import.meta.url)), true)
await api.Init()
api.SetLogLevel(WEBIFC.LogLevel.LOG_LEVEL_OFF)
const fd = openSync(resolve(source.path), 'r')
const report = { source: source.path, ids, versions: { fragments: '3.6.0', webIfc: '0.0.78' }, items: [] }
const start = performance.now()
const withoutVoids = process.argv.includes('--without-voids')
try {
  const modelId = api.OpenModelFromCallback((offset, size) => {
    const buffer = new Uint8Array(size)
    return buffer.subarray(0, readSync(fd, buffer, 0, size, offset))
  }, { COORDINATE_TO_ORIGIN: true })
  report.parseMs = performance.now() - start
  if (withoutVoids) {
    for (const relationId of [114075, 321017, 322947, 325851, 326807]) api.DeleteLine(modelId, relationId)
    api.ResetCache(modelId)
  }
  const pass = withoutVoids ? 'withoutVoidsBeforeFirstMesh' : 'default'
  const inspectFlat = flat => {
    const line = api.GetLine(modelId, flat.expressID)
    const item = { pass, expressId: flat.expressID, guid: line.GlobalId.value, name: line.Name?.value, meshes: [] }
    for (let g = 0; g < flat.geometries.size(); g++) {
      const placed = flat.geometries.get(g)
      const geometry = api.GetGeometry(modelId, placed.geometryExpressID)
      const index = api.GetIndexArray(geometry.GetIndexData(), geometry.GetIndexDataSize()).slice()
      const vertices = api.GetVertexArray(geometry.GetVertexData(), geometry.GetVertexDataSize()).slice()
      geometry.delete()
      const matrix = new THREE.Matrix4().fromArray(placed.flatTransformation)
      const scale = new THREE.Vector3(), position = new THREE.Vector3(), rotation = new THREE.Quaternion()
      matrix.decompose(position, rotation, scale)
      const positions = new Float32Array(vertices.length / 2)
      const normals = new Float32Array(vertices.length / 2)
      for (let i = 0; i < vertices.length; i += 6) {
        positions[i / 2] = vertices[i] * scale.x
        positions[i / 2 + 1] = vertices[i + 1] * scale.y
        positions[i / 2 + 2] = vertices[i + 2] * scale.z
        normals.set(vertices.subarray(i + 3, i + 6), i / 2)
      }
      const result = { geometryId: placed.geometryExpressID, vertices: vertices.length / 6, triangles: index.length / 3, scale: scale.toArray(), transform: placed.flatTransformation, shellTests: [] }
      if (index.length && vertices.length) {
        for (const mode of ['default', 'threshold0', 'raw']) {
          try {
            const shell = GeomsFbUtils.getShellData({ position: positions, normals, index, category: line.type, raw: mode === 'raw', settings: { ...importer.geometryProcessSettings, ...(mode === 'threshold0' ? { threshold: 0 } : {}) } })
            result.shellTests.push({ mode, points: shell.points.length, profiles: shell.profiles.size, holes: shell.holes.size, bbox: shell.bbox })
          } catch (error) {
            result.shellTests.push({ mode, error: error.message, stack: error.stack })
          }
        }
      }
      item.meshes.push(result)
    }
    report.items.push(item)
  }
  api.StreamMeshes(modelId, ids, inspectFlat)
  report.coordinates = api.GetCoordinationMatrix(modelId)
  api.CloseModel(modelId)
} finally {
  api.Dispose()
  closeSync(fd)
  report.elapsedMs = performance.now() - start
  report.peakRssBytes = process.resourceUsage().maxRSS * 1024
  writeFileSync(resolve(`.runtime/fragments/missing-walls-webifc${withoutVoids ? '-without-voids' : ''}.json`), JSON.stringify(report, null, 2))
  console.log(JSON.stringify(report))
}
