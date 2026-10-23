#!/usr/bin/env node
// Explicit opt-in. Existing real-data profile is read-only; no AI or seed calls.
import { createRequire } from 'node:module'
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'
import { resolve, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { createHash } from 'node:crypto'
import { execFileSync } from 'node:child_process'
import os from 'node:os'

if (process.env.WORKSPACE_VIEWER_BENCH !== '1') throw new Error('Set WORKSPACE_VIEWER_BENCH=1; requires imported real models')
const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..')
const require = createRequire(resolve(root, 'bim-main/frontend/package.json'))
const { chromium } = require('playwright')
const baseURL = process.env.WORKSPACE_E2E_URL || 'http://127.0.0.1:8000'
const output = resolve(process.env.BIM_BENCH_OUTPUT || '/private/tmp/bim-viewer-benchmark.json')
const cycles = Number(process.env.BIM_BENCH_CYCLES || 3)
const projects = (process.env.BIM_BENCH_PROJECTS || 'digital_hub,sixty5').split(',')
const timeoutMs = Number(process.env.BIM_BENCH_TIMEOUT_MS || 180_000)
const thresholds = { loadMs: timeoutMs, heartbeatGapMs: 2000, retainedHeapAndBackingGrowthBytes: 64 * 1024 ** 2, retainedRendererGrowthBytes: 128 * 1024 ** 2 }
const imported = JSON.parse(readFileSync(resolve(root, 'bim-data/reports/workspace-import.json'), 'utf8')).files
const report = { startedAt: new Date().toISOString(), baseURL, cycles, thresholds, host: { platform: os.platform(), release: os.release(), arch: os.arch(), cpus: os.cpus().map(c => c.model), totalMemoryBytes: os.totalmem() }, mode: 'isolated headless installed Chrome, default graphics backend, one page, cache disabled by write-blocking routes', phases: [], writes: [], errors: [], requestFailures: [], requests: [], samples: [], assets: [], limitations: ['Renderer RSS sums isolated browser renderer processes; excludes GPU/driver memory. Full Runtime.getHeapUsage follows forced GC; usedSize plus backingStorageSize includes typed-array backing stores. embedderHeapUsedSize remains separately reported. These are not total browser memory.', 'Heartbeat uses a 100 ms main-thread timer. Background scheduling, other host processes and rendering mode affect results. Other workspace browser tests may run on this Mac; timing is observed host-load evidence, not a controlled unloaded-host comparison. One-second RSS samples can miss shorter peaks.', 'Read-only public imported data; no database writes, AI calls, import or conversion. Finite repetitions do not prove absence of all leaks.'] }
const save = () => { mkdirSync(dirname(output), { recursive: true }); writeFileSync(output, JSON.stringify(report, null, 2) + '\n') }
report.models = imported.filter(row => projects.includes(row.source_id) && (row.source_id !== 'sixty5' || /\/(?:arc|plumbing|ventilation)\.ifc$/.test(row.relative_path))).map(row => ({ project: row.source_id, title: row.title, buildingId: row.building_id, versionId: row.version_id, originalSha256: row.sha256, originalPath: row.relative_path }))
report.untested = ['Sixty5 electrical, facade, kitchen and structure; all seven disciplines together', 'Other machines, mobile browsers, arbitrary models and sustained FPS targets']
report.backendCacheAtStart = process.env.BIM_BENCH_BACKEND_STATE || 'Not controlled; use request timings to distinguish metadata cache misses/hits'
let browser, page, cdp, browserCDP, sampling = false, sampleBusy = false, phase = 'setup', expectedObjects = {}
const bounded = (promise, ms, name) => Promise.race([promise, new Promise((_, reject) => { const timer = setTimeout(() => reject(new Error(`${name} exceeded ${ms} ms`)), ms); timer.unref() })])
async function sample() {
  if (sampleBusy || !browserCDP) return
  sampleBusy = true
  try {
    const { processInfo } = await browserCDP.send('SystemInfo.getProcessInfo')
    const ids = processInfo.filter(p => p.type === 'renderer').map(p => p.id)
    const rows = ids.length ? execFileSync('ps', ['-o', 'rss=', '-p', ids.join(',')], { encoding: 'utf8' }).trim().split(/\s+/).map(Number) : []
    report.samples.push({ elapsedMs: Date.now() - started, phase, rendererRssBytes: rows.reduce((a, b) => a + b * 1024, 0), rendererPids: ids, hostLoadAverage: os.loadavg(), hostFreeMemoryBytes: os.freemem() })
    if (report.samples.length % 5 === 0) save()
  } catch (error) { if (!report.rssError) report.rssError = error.message }
  finally { sampleBusy = false }
}
const started = Date.now()
process.once('SIGINT', () => {
  report.interruptedAt = new Date().toISOString()
  report.interruptionReason = 'Operator stopped this isolated benchmark; incomplete phases are unverified.'
  sampling = false; save(); void browser?.close()
})
async function measure(name, action) {
  phase = name
  const row = { name, startedAt: new Date().toISOString(), passed: false }
  report.phases.push(row); save()
  const before = Date.now()
  try {
    await bounded(page.evaluate(() => { window.__benchGaps = []; window.__benchLast = performance.now() }), 5000, 'heartbeat reset')
    await bounded(action(), timeoutMs, name)
    row.elapsedMs = Date.now() - before
    row.footer = await page.locator('.wb-model .wb-viewport-footer').innerText({ timeout: 5000 })
    row.maxHeartbeatGapMs = await bounded(page.evaluate(() => Math.max(0, ...window.__benchGaps)), 5000, 'heartbeat read')
    await cdp.send('HeapProfiler.collectGarbage')
    row.retainedMemory = await cdp.send('Runtime.getHeapUsage')
    row.retainedHeapBytes = row.retainedMemory.usedSize
    row.retainedHeapAndBackingBytes = row.retainedMemory.usedSize + row.retainedMemory.backingStorageSize
    row.assetsUnchanged = report.assets.length > 0 && report.assets.every(asset => {
      const path = new URL(asset.url).pathname
      if (!/^\/assets\/[^/]+\.(?:js|css)$/.test(path)) return false
      try { return createHash('sha256').update(readFileSync(resolve(root, 'bim-main/frontend/dist', path.slice(1)))).digest('hex') === asset.sha256 } catch { return false }
    })
    if (!row.assetsUnchanged) throw new Error('Served JavaScript/CSS assets changed during measurement; freeze dist and rerun')
    await sample(); row.rendererRssBytes = report.samples.at(-1)?.rendererRssBytes
    row.passed = row.elapsedMs <= thresholds.loadMs && row.maxHeartbeatGapMs <= thresholds.heartbeatGapMs && row.assetsUnchanged
  } catch (error) { row.elapsedMs = Date.now() - before; row.error = error.message; row.body = await bounded(page.locator('body').innerText(), 3000, 'failure body').catch(() => 'Renderer unresponsive'); throw error }
  finally { save(); console.log(JSON.stringify(row)) }
}
async function settled(count) {
  await page.waitForFunction(expected => {
    const footer = document.querySelector('.wb-model .wb-viewport-footer')?.textContent || ''
    return !document.querySelector('.wb-model-loading') && !document.querySelector('.wb-model .wb-viewport-error') && new RegExp(`^${expected} modeller ·`).test(footer)
  }, count, { timeout: timeoutMs })
  const error = page.locator('.wb-viewport-error')
  if (await error.count()) throw new Error(await error.innerText())
}
async function choose(names) {
  const boxes = page.locator('.model-library-row input[type=checkbox]')
  for (let i = 0; i < await boxes.count(); i++) {
    const box = boxes.nth(i); const label = await box.getAttribute('aria-label')
    const wanted = names.some(name => label.includes(name))
    if (await box.isChecked() !== wanted) await box.setChecked(wanted, { timeout: 15_000 })
  }
  await settled(names.length)
  const footer = await page.locator('.wb-model .wb-viewport-footer').innerText()
  for (const name of names) if (!footer.includes(name)) throw new Error(`Expected ${name} in committed scene: ${footer}`)
  const count = names.reduce((total, name) => total + expectedObjects[name], 0)
  if (!footer.includes(`· ${count} objekt ·`)) throw new Error(`Expected ${count} original-verified objects: ${footer}`)
}
async function exerciseViewport() {
  const before = Date.now()
  const canvas = await page.locator('.wb-model-canvas').boundingBox()
  if (!canvas) throw new Error('Model canvas has no interactive bounds')
  const x = canvas.x + canvas.width / 2, y = canvas.y + canvas.height / 2
  await page.mouse.move(x, y); await page.mouse.down()
  await page.mouse.move(x + 80, y + 30, { steps: 8 }); await page.mouse.up()
  await page.mouse.wheel(0, -120)
  const frameIntervalsMs = await bounded(page.evaluate(() => new Promise(resolve => {
    const intervals = []; let previous = performance.now()
    const tick = now => { intervals.push(now - previous); previous = now; if (intervals.length === 10) resolve(intervals); else requestAnimationFrame(tick) }
    requestAnimationFrame(tick)
  })), 10_000, 'orbit/zoom frame response')
  const maxFrameIntervalMs = Math.max(...frameIntervalsMs)
  return { elapsedMs: Date.now() - before, frameIntervalsMs, maxFrameIntervalMs, passed: maxFrameIntervalMs <= thresholds.heartbeatGapMs }
}
try {
  browser = await chromium.launch({ executablePath: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless: true })
  report.chromeVersion = browser.version()
  browserCDP = await browser.newBrowserCDPSession()
  report.graphics = await browserCDP.send('SystemInfo.getInfo')
  const context = await browser.newContext({ viewport: { width: 1512, height: 982 } })
  page = await context.newPage(); page.setDefaultTimeout(15_000)
  cdp = await context.newCDPSession(page)
  page.on('pageerror', error => report.errors.push({ phase, message: error.message }))
  page.on('crash', () => { report.errors.push({ phase, message: 'Renderer crash' }); save() })
  page.on('requestfailed', request => report.requestFailures.push({ phase, url: request.url(), error: request.failure()?.errorText }))
  page.on('request', request => { if (request.url().includes('/api/')) report.requests.push({ phase, url: request.url(), atMs: Date.now() - started }) })
  await page.route('**/*', route => {
    const request = route.request(); const url = request.url()
    if (new URL(url).origin !== new URL(baseURL).origin && !url.startsWith('data:')) { report.writes.push(`External request blocked: ${url}`); return route.abort() }
    if (url.includes('/api/') && !['GET', 'HEAD'].includes(request.method())) { report.writes.push(`${request.method()} ${url}`); return route.abort() }
    return route.continue()
  })
  page.on('response', async response => {
    if (response.url().includes('/api/')) {
      const request = report.requests.findLast(row => row.url === response.url())
      if (request) { request.status = response.status(); request.responseAtMs = Date.now() - started; request.contentLength = response.headers()['content-length'] }
    }
    if (!response.url().includes('/assets/') || !/\.(?:js|css)(?:\?|$)/.test(response.url())) return
    try { const body = await response.body(); report.assets.push({ url: response.url(), bytes: body.length, sha256: createHash('sha256').update(body).digest('hex') }) } catch {}
  })
  await page.addInitScript(() => { window.__benchGaps = []; window.__benchLast = performance.now(); setInterval(() => { const now = performance.now(); window.__benchGaps.push(now - window.__benchLast); window.__benchLast = now }, 100); localStorage.setItem('bim.libraryOpen', 'true') })
  const timer = setInterval(() => { if (sampling) void sample() }, 1000)
  timer.unref(); sampling = true
  for (const project of projects) {
    const rows = imported.filter(row => row.source_id === project)
    if (!rows.length) throw new Error(`No imported ${project}`)
    // Independent converted-object counts verified against originals in D-076.
    expectedObjects = project === 'digital_hub' ? { Arkitektur: 1013, 'Vatten och avlopp': 1034, Ventilation: 1310, Värme: 1795 } : { Arkitektur: 16760, VS: 22703, Ventilation: 12034 }
    await page.addInitScript(id => localStorage.setItem('bim.buildingId', id), rows[0].building_id)
    phase = `${project}:navigation`
    const navigationStart = Date.now()
    await page.goto(baseURL, { waitUntil: 'domcontentloaded' })
    await measure(`${project}:initial-architecture`, () => settled(1))
    report.phases.at(-1).navigationToReadyMs = Date.now() - navigationStart
    const architecture = project === 'digital_hub' ? 'Arkitektur' : 'Arkitektur'
    const heavy = project === 'digital_hub' ? 'Vatten och avlopp' : 'VS'
    const multiple = project === 'digital_hub' ? ['Arkitektur', 'Ventilation', 'Värme', 'Vatten och avlopp'] : ['Arkitektur', 'Ventilation', 'VS']
    report.phases.at(-1).project = project
    for (let cycle = 1; cycle <= cycles; cycle++) {
      await measure(`${project}:${cycle}:heavy-single`, () => choose([heavy]))
      await measure(`${project}:${cycle}:architecture-return`, () => choose([architecture]))
      await measure(`${project}:${cycle}:multiple-disciplines`, () => choose(multiple))
      report.phases.at(-1).interaction = await bounded(exerciseViewport(), 15_000, 'orbit/zoom interaction')
      report.phases.at(-1).passed &&= report.phases.at(-1).interaction.passed
      if (cycle === cycles) {
        const screenshot = output.replace(/\.json$/, '') + `-${project}.png`
        await page.screenshot({ path: screenshot }); report.phases.at(-1).screenshot = screenshot
      }
      await measure(`${project}:${cycle}:architecture-retained`, () => choose([architecture]))
      await measure(`${project}:${cycle}:cancel-and-recover`, async () => {
        const heavyBox = page.getByRole('checkbox', { name: new RegExp(`Visa .*${heavy} i samordnad vy`) })
        const requested = page.waitForRequest(request => request.url().includes('/artifact'), { timeout: 15_000 })
        await heavyBox.check(); await requested
        await page.waitForTimeout(250)
        const cancel = page.getByRole('button', { name: 'Avbryt laddning', exact: true })
        if (await cancel.count()) {
          await cancel.click({ timeout: 15_000 })
          await page.getByRole('alert').filter({ hasText: 'Laddningen avbröts' }).waitFor({ timeout: 5000 })
        }
        await heavyBox.uncheck({ timeout: 15_000 }); await settled(1)
        await page.waitForTimeout(1000); await settled(1)
      })
    }
  }
  report.retention = projects.map(project => {
    const rows = report.phases.filter(row => row.name.startsWith(`${project}:`) && row.name.endsWith(':architecture-retained'))
    const first = rows[0], last = rows.at(-1)
    const heapGrowthBytes = first && last ? last.retainedHeapBytes - first.retainedHeapBytes : null
    const heapAndBackingGrowthBytes = first && last ? last.retainedHeapAndBackingBytes - first.retainedHeapAndBackingBytes : null
    const rendererGrowthBytes = first && last ? last.rendererRssBytes - first.rendererRssBytes : null
    return { project, points: rows.length, retainedMemory: rows.map(row => row.retainedMemory), retainedHeapAndBackingBytes: rows.map(row => row.retainedHeapAndBackingBytes), retainedRendererRssBytes: rows.map(row => row.rendererRssBytes), heapGrowthBytes, heapAndBackingGrowthBytes, rendererGrowthBytes, passed: rows.length >= 3 && heapAndBackingGrowthBytes <= thresholds.retainedHeapAndBackingGrowthBytes && rendererGrowthBytes <= thresholds.retainedRendererGrowthBytes }
  })
  report.peakSampledRendererRssBytes = Math.max(0, ...report.samples.map(row => row.rendererRssBytes))
  report.passed = report.phases.every(row => row.passed) && report.retention.every(row => row.passed) && report.writes.length === 0 && report.errors.length === 0
} catch (error) { report.failure = error.stack; report.passed = false; console.error(error.message) }
finally { sampling = false; report.finishedAt = new Date().toISOString(); report.elapsedMs = Date.now() - started; save(); await browser?.close(); console.log(output) }
if (!report.passed) process.exitCode = 1
