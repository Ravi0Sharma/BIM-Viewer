// Isolated CPU experiment: serves only two public model fixtures; never opens the database.
import { createRequire } from 'node:module'
import { fileURLToPath } from 'node:url'
import { resolve } from 'node:path'
import { createReadStream, readFileSync, readdirSync, statSync, mkdtempSync, writeFileSync } from 'node:fs'
import { execFileSync } from 'node:child_process'
import { tmpdir } from 'node:os'

export const root = fileURLToPath(new URL('../../../', import.meta.url))
export const sourceRef = process.env.VIEWER_CPU_BASELINE_REF || null
if (sourceRef && !/^[a-f0-9]{40}$/.test(sourceRef)) throw new Error('VIEWER_CPU_BASELINE_REF must be a full Git commit SHA')
if (sourceRef && process.env.VIEWER_CPU_SOURCE_ROOT) throw new Error('Choose BASELINE_REF or SOURCE_ROOT')
export const sourceRoot = sourceRef ? mkdtempSync(resolve(tmpdir(), 'viewer-cpu-source-')) : resolve(process.env.VIEWER_CPU_SOURCE_ROOT || resolve(root, 'bim-main/frontend/src/workspace/viewports'))
if (sourceRef) for (const name of ['modelLoading.ts','meshStream.ts','meshGeometry.ts','loadWork.ts','types.ts']) writeFileSync(resolve(sourceRoot,name),execFileSync('git',['show',`${sourceRef}:bim-main/frontend/src/workspace/viewports/${name}`],{cwd:root}))
export const candidatePath = process.env.VIEWER_CPU_PARSER ? resolve(process.env.VIEWER_CPU_PARSER) : null
const require = createRequire(resolve(root, 'bim-main/frontend/package.json'))
const { createServer } = await import(require.resolve('vite'))
const imports = JSON.parse(readFileSync(resolve(root, 'bim-data/reports/workspace-import.json'))).files
export const models = Object.fromEntries(['digital_hub', 'sixty5'].map(project => {
  const row = imports.find(row => row.source_id === project && row.relative_path.endsWith('/plumbing.ifc'))
  const parent = resolve(root, 'bim-main/.runtime/app/workspace/artifacts', row.version_id)
  const candidates = readdirSync(parent).map(name => resolve(parent, name, 'model.mesh.json')).filter(path => { try { return statSync(path).isFile() } catch { return false } })
  if (candidates.length !== 1) throw new Error(`Expected one immutable artifact: ${project}`)
  return [project, { path: candidates[0], bytes: statSync(candidates[0]).size, versionId: row.version_id, title: row.title }]
}))

function once(code, from, to) {
  if (code.split(from).length !== 2) throw new Error(`Instrumentation source changed: ${from}`)
  return code.replace(from, to)
}
export async function startServer() {
  const server = await createServer({
    configFile: false, root: fileURLToPath(new URL('.', import.meta.url)), publicDir: false,
    resolve: { alias: { '@xeokit/xeokit-sdk': require.resolve('@xeokit/xeokit-sdk'), '@app/workspace/viewports': sourceRoot } },
    server: { host: '127.0.0.1', port: 8025, strictPort: true, fs: { allow: [root, sourceRoot, ...(candidatePath ? [candidatePath] : [])] } },
    plugins: [{ name: 'cpu-experiment', enforce: 'pre',
      configureServer(server) {
        server.middlewares.use((req, res, next) => {
          if (!['GET', 'HEAD'].includes(req.method)) { res.statusCode = 405; return res.end() }
          const match = /^\/fixture\/(digital_hub|sixty5)$/.exec(req.url)
          if (!match) return next()
          const model = models[match[1]]
          res.setHeader('Content-Type', 'application/json'); res.setHeader('Content-Length', model.bytes)
          if (req.method === 'HEAD') return res.end()
          createReadStream(model.path).pipe(res)
        })
      },
      transform(code, id) {
        if (id.endsWith('/modelLoading.ts')) {
          if (candidatePath) code = once(code, "import { meshObjects } from './meshStream'", `import { meshObjects as baselineObjects } from './meshStream'\nimport { meshObjects as candidateObjects } from '/@fs${candidatePath}'\nconst meshObjects = (...args) => (globalThis.__cpuConfig.parser ? candidateObjects : baselineObjects)(...args)`)
          code = once(code, 'maxGeometryBatchSize: 250000', 'maxGeometryBatchSize: globalThis.__cpuConfig.batch')
          code = once(code, 'batchVertices >= 250000', 'batchVertices >= globalThis.__cpuConfig.batch')
          code = once(code, "const config = { id: meshId,", "const config = { ...(globalThis.__cpuConfig.edges ? {} : { edgeIndices: [] }), id: meshId,")
          code = code.replaceAll('edges: true', 'edges: globalThis.__cpuConfig.edges')
          code = once(code, 'await prepareMeshGeometry(object, work)', "await globalThis.__cpuMeasure.async('geometry', () => prepareMeshGeometry(object, work))")
        }
        if (id.endsWith('/meshStream.ts')) code = once(code, 'JSON.parse(buffer.slice(start, i + 1))', "globalThis.__cpuMeasure.sync('parse', () => JSON.parse(buffer.slice(start, i + 1)))")
        return code
      },
    }],
  })
  await server.listen(); return server
}
