// Read-only comparison of every decoded object; no API, browser or database.
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { createReadStream } from 'node:fs'
import { mkdtemp, readFile, readdir, rm, stat, writeFile } from 'node:fs/promises'
import { createRequire } from 'node:module'
import { tmpdir } from 'node:os'
import { dirname, relative, resolve } from 'node:path'
import { Readable } from 'node:stream'
import { fileURLToPath } from 'node:url'

if (process.env.VIEWER_CPU_BENCH !== '1') throw new Error('Set VIEWER_CPU_BENCH=1 for the read-only artifact parity check')
const root = fileURLToPath(new URL('../../../', import.meta.url))
const sourcePath = 'bim-main/frontend/src/workspace/viewports/meshStream.ts'
const baselineRef = '2d62e62c63b93958da05d929da481587f4d86956'
const sha256 = value => createHash('sha256').update(value).digest('hex')
const baselineSource = execFileSync('git', ['show', `${baselineRef}:${sourcePath}`], { cwd: root, encoding: 'utf8' })
const candidateSource = await readFile(resolve(root, sourcePath), 'utf8')
const require = createRequire(resolve(root, 'bim-main/frontend/package.json'))
const compilerPackage = require.resolve('typescript/package.json')
const compiler = JSON.parse(await readFile(compilerPackage, 'utf8'))
const temporary = await mkdtemp(resolve(tmpdir(), 'viewer-cpu-parity-'))
const parsers = {}
try {
  for (const [name, source] of Object.entries({ baseline: baselineSource, candidate: candidateSource })) await writeFile(resolve(temporary, `${name}.ts`), source)
  // Installed TypeScript 7 has no legacy transpileModule API. Its compiler emits
  // these isolated modules without type checking or resolving type-only imports.
  execFileSync(process.execPath, [resolve(dirname(compilerPackage), 'bin/tsc'), '--ignoreConfig', '--noCheck', '--noResolve', '--target', 'ES2022', '--module', 'ESNext', '--outDir', resolve(temporary, 'js'), resolve(temporary, 'baseline.ts'), resolve(temporary, 'candidate.ts')], { cwd: root, stdio: 'pipe' })
  for (const name of ['baseline', 'candidate']) {
    const code = await readFile(resolve(temporary, 'js', `${name}.js`))
    parsers[name] = (await import('data:text/javascript;base64,' + code.toString('base64'))).meshObjects
  }
} finally { await rm(temporary, { recursive: true, force: true }) }

const imports = JSON.parse(await readFile(resolve(root, 'bim-data/reports/workspace-import.json'), 'utf8')).files
const report = {
  startedAt: new Date().toISOString(), node: process.version, typescript: compiler.version,
  method: '64 KiB file stream; SHA-256 of UTF-8 byte length + colon + JSON.stringify(object), in yield order. All decoded fields included.',
  baseline: { ref: baselineRef, sourcePath, sha256: sha256(baselineSource) },
  candidate: { sourcePath, sha256: sha256(candidateSource) }, chunkBytes: 65536, models: [],
}
for (const project of ['digital_hub', 'sixty5']) {
  const row = imports.find(row => row.source_id === project && row.relative_path.endsWith('/plumbing.ifc'))
  if (!row) throw new Error(`Missing imported fixture: ${project}`)
  const parent = resolve(root, 'bim-main/.runtime/app/workspace/artifacts', row.version_id)
  const candidates = []
  for (const name of await readdir(parent)) {
    const path = resolve(parent, name, 'model.mesh.json')
    if (await stat(path).then(value => value.isFile(), () => false)) candidates.push(path)
  }
  if (candidates.length !== 1) throw new Error(`Expected one immutable artifact: ${project}`)
  const path = candidates[0], entries = {}
  for (const [name, parse] of Object.entries(parsers)) {
    const response = new Response(Readable.toWeb(createReadStream(path, { highWaterMark: report.chunkBytes })))
    const hash = createHash('sha256')
    let objects = 0, vertices = 0, indices = 0, jsonBytes = 0
    for await (const object of parse(response)) {
      const json = JSON.stringify(object), bytes = Buffer.byteLength(json)
      hash.update(String(bytes) + ':'); hash.update(json)
      objects++; vertices += (object.positions?.length ?? 0) / 3; indices += object.indices?.length ?? 0; jsonBytes += bytes
    }
    entries[name] = { sha256: hash.digest('hex'), objects, vertices, indices, jsonBytes }
    assert.equal(response.body.locked, false)
  }
  assert.deepEqual(entries.candidate, entries.baseline, project)
  const artifactHash = createHash('sha256')
  for await (const chunk of createReadStream(path)) artifactHash.update(chunk)
  const result = { project, versionId: row.version_id, artifact: { path: relative(root, path), bytes: (await stat(path)).size, sha256: artifactHash.digest('hex') }, status: 'identical', decoded: entries.baseline }
  report.models.push(result)
  console.log(JSON.stringify(result))
}
report.completedAt = new Date().toISOString()
const output = resolve(process.env.VIEWER_CPU_PARITY_OUTPUT || resolve(tmpdir(), 'viewer-cpu-parity.json'))
await writeFile(output, JSON.stringify(report, null, 2) + '\n')
console.log(`Parity passed: ${output}`)
