#!/usr/bin/env node
// Opt-in, read-only real-model test. Requires viewer_benchmark_api on loopback.
import { createRequire } from 'node:module'
import { readFileSync, writeFileSync } from 'node:fs'
import { resolve, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { createHash } from 'node:crypto'
import { execFileSync } from 'node:child_process'
import assert from 'node:assert/strict'

if (process.env.WORKSPACE_VIEWER_BENCH !== '1') throw new Error('Set WORKSPACE_VIEWER_BENCH=1; use the isolated read-only API')
const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..')
const { chromium } = createRequire(resolve(root, 'bim-main/frontend/package.json'))('playwright')
const baseURL = process.env.WORKSPACE_E2E_URL || 'http://127.0.0.1:8023'
if (!['127.0.0.1', 'localhost'].includes(new URL(baseURL).hostname)) throw new Error('Loopback only')
const output = process.env.BIM_BENCH_OUTPUT || '/private/tmp/bim-model-switching.json'
const projects = (process.env.BIM_BENCH_PROJECTS || 'digital_hub,sixty5').split(',')
const imports = JSON.parse(readFileSync(resolve(root, 'bim-data/reports/workspace-import.json'), 'utf8')).files
const report = { date: new Date().toISOString(), baseURL, thresholds: { cachedMs: 2000, heartbeatGapMs: 300, heapGrowthBytes: 64 * 1024 ** 2 }, phases: [], requests: [], writes: [], errors: [], assets: {}, projects: [] }
const save = () => writeFileSync(output, JSON.stringify(report, null, 2) + '\n')
const browser = await chromium.launch({ executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless: true })
try {
  report.chrome = browser.version()
  const system = await browser.newBrowserCDPSession()
  const context = await browser.newContext({ viewport: { width: 1512, height: 982 } })
  const page = await context.newPage(); page.setDefaultTimeout(15000)
  const cdp = await context.newCDPSession(page)
  await page.route('**/*', route => {
    const request = route.request()
    if (new URL(request.url()).origin !== new URL(baseURL).origin || !['GET','HEAD'].includes(request.method())) {
      report.writes.push(`${request.method()} ${request.url()}`); return route.abort()
    }
    return route.continue()
  })
  page.on('pageerror', error => report.errors.push(error.message))
  page.on('request', request => { if (request.url().includes('/artifact')) report.requests.push({ url: request.url(), time: Date.now() }) })
  page.on('response', async response => {
    if (/\/assets\/[^/]+\.(?:js|css)$/.test(new URL(response.url()).pathname)) {
      const path = new URL(response.url()).pathname.slice(1)
      report.assets[path] = createHash('sha256').update(readFileSync(resolve(root, 'bim-main/frontend/dist', path))).digest('hex')
    }
  })
  await page.addInitScript(() => {
    localStorage.setItem('bim.libraryOpen', 'true')
    const state = { gaps: [], last: performance.now(), priorities: { background: 0, 'user-visible': 0 } }
    window.__switchMetrics = state
    setInterval(() => { const now = performance.now(); state.gaps.push(now - state.last); state.last = now }, 50)
    const scheduler = window.scheduler
    if (scheduler?.postTask) Object.defineProperty(window, 'scheduler', { configurable: true, value: { postTask: (run, options) => {
      state.priorities[options.priority]++; return scheduler.postTask(run, options)
    } } })
  })
  const settled = count => page.waitForFunction(count => !document.querySelector('.wb-model-loading') && document.querySelector('.wb-model .wb-viewport-footer')?.textContent.startsWith(`${count} modeller ·`), count, { timeout: 180000 })
  const memory = async () => {
    await cdp.send('HeapProfiler.collectGarbage')
    const heap = await cdp.send('Runtime.getHeapUsage')
    const { processInfo } = await system.send('SystemInfo.getProcessInfo')
    const ids = processInfo.filter(process => process.type === 'renderer').map(process => process.id)
    const rss = ids.length ? execFileSync('ps', ['-o', 'rss=', '-p', ids.join(',')], { encoding: 'utf8' }).trim().split(/\s+/).map(Number).reduce((a,b) => a+b*1024,0) : 0
    return { heapAndBackingBytes: heap.usedSize + heap.backingStorageSize, rendererRssBytes: rss }
  }
  async function measure(name, action, cached = false) {
    await page.evaluate(() => { window.__switchMetrics.gaps = []; window.__switchMetrics.last = performance.now() })
    const start = Date.now(); await action()
    const elapsedMs = Date.now() - start
    const metrics = await page.evaluate(() => ({ maxHeartbeatGapMs: Math.max(0, ...window.__switchMetrics.gaps), priorities: { ...window.__switchMetrics.priorities } }))
    const row = { name, elapsedMs, ...metrics, memory: await memory(), footer: await page.locator('.wb-model .wb-viewport-footer').innerText() }
    report.phases.push(row); save(); console.log(JSON.stringify(row))
    assert.ok(metrics.maxHeartbeatGapMs <= report.thresholds.heartbeatGapMs, `${name}: heartbeat gap`)
    if (cached) assert.ok(elapsedMs <= report.thresholds.cachedMs, `${name}: cached toggle`)
    return row
  }
  for (const project of projects) {
    const rows = imports.filter(row => row.source_id === project)
    const plumbing = rows.find(row => /\/plumbing\.ifc$/.test(row.relative_path))
    assert.ok(plumbing, `${project}: imported plumbing`)
    await page.goto(`${baseURL}/`)
    await page.evaluate(id => localStorage.setItem('bim.buildingId', id), plumbing.building_id)
    await page.reload()
    await measure(`${project}:architecture`, () => settled(1))
    const box = page.getByRole('checkbox', { name: `Visa ${plumbing.title} i samordnad vy`, exact: true })
    const artifactReads = () => report.requests.filter(request => request.url.includes(`/model-versions/${plumbing.version_id}/artifact`)).length
    const beforeReads = artifactReads()
    const promoted = await measure(`${project}:background-promoted`, async () => {
      const started = page.waitForRequest(request => request.url().includes(`/model-versions/${plumbing.version_id}/artifact`), { timeout: 60000 })
      void started.catch(() => {})
      await box.check(); await started; await page.waitForTimeout(250)
      await box.uncheck(); await settled(1)
      await page.waitForTimeout(800)
      await box.check(); await settled(2)
    })
    assert.equal(artifactReads() - beforeReads, 1, 'Promotion must reuse the in-flight fetch')
    assert.ok(promoted.priorities.background > 0 && promoted.priorities['user-visible'] > 0, 'Both loading priorities must run')
    const returns = []
    for (let cycle = 1; cycle <= 3; cycle++) {
      returns.push(await measure(`${project}:${cycle}:off`, async () => { await box.uncheck(); await settled(1) }, true))
      await measure(`${project}:${cycle}:cached-on`, async () => { await box.check(); await settled(2) }, true)
      assert.equal(artifactReads() - beforeReads, 1, 'Cached toggles must not fetch again')
    }
    const growth = returns.at(-1).memory.heapAndBackingBytes - returns[0].memory.heapAndBackingBytes
    assert.ok(growth <= report.thresholds.heapGrowthBytes, `${project}: repeated cache retention`)
    await page.screenshot({ path: output.replace(/\.json$/, '') + `-${project}.png` })
    report.projects.push({ project, artifactReads: artifactReads() - beforeReads, returnHeapGrowthBytes: growth, objects: project === 'sixty5' ? 39463 : 2047 })
    assert.ok(promoted.footer.includes(`${report.projects.at(-1).objects} objekt`), 'Expected complete object count')
    if (project === 'sixty5') {
      // This real model exceeds the spare's 256 MiB CPU-geometry budget.
      const ventilation = rows.find(row => /\/ventilation\.ifc$/.test(row.relative_path))
      const vent = page.getByRole('checkbox', { name: `Visa ${ventilation.title} i samordnad vy`, exact: true })
      const reads = () => report.requests.filter(request => request.url.includes(`/model-versions/${ventilation.version_id}/artifact`)).length
      const loaded = await measure(`${project}:three-disciplines`, async () => { await vent.check(); await settled(3) })
      assert.ok(loaded.footer.includes('51497 objekt'), 'All three original-verified disciplines')
      await measure(`${project}:over-budget-off`, async () => { await vent.uncheck(); await settled(2) })
      const restarted = page.waitForRequest(request => request.url().includes(`/model-versions/${ventilation.version_id}/artifact`), { timeout: 60000 })
      void restarted.catch(() => {})
      await vent.check(); await restarted
      await page.getByRole('button', { name: 'Avbryt laddning', exact: true }).click()
      await vent.uncheck(); await settled(2)
      assert.equal(reads(), 2, 'Over-budget model must be evicted instead of retained')
      report.projects.at(-1).overBudgetEvictedAndRetryCancelled = true
    }
  }
  assert.equal(report.writes.length, 0); assert.equal(report.errors.length, 0)
  assert.ok(Object.keys(report.assets).length > 0)
  for (const [path, hash] of Object.entries(report.assets)) assert.equal(createHash('sha256').update(readFileSync(resolve(root, 'bim-main/frontend/dist', path))).digest('hex'), hash, 'Build must remain frozen')
  report.passed = true
} catch (error) { report.passed = false; report.failure = error.stack; process.exitCode = 1; console.error(error.message) }
finally { save(); await browser.close(); console.log(output) }
