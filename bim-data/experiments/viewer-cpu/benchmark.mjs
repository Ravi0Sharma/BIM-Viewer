// Opt-in network-free CPU comparison. Run sequentially; do not run app benchmarks alongside.
import { createRequire } from 'node:module'
import { readFileSync, writeFileSync, mkdirSync, createReadStream } from 'node:fs'
import { resolve, dirname } from 'node:path'
import { createHash } from 'node:crypto'
import { execFileSync } from 'node:child_process'
import os from 'node:os'
import { root, sourceRoot, sourceRef, candidatePath, startServer, models } from './server.mjs'

if (process.env.VIEWER_CPU_BENCH !== '1') throw new Error('Set VIEWER_CPU_BENCH=1')
const { chromium } = createRequire(resolve(root, 'bim-main/frontend/package.json'))('playwright')
const cycles = Number(process.env.VIEWER_CPU_CYCLES || 3)
const projects = (process.env.VIEWER_CPU_PROJECTS || 'digital_hub,sixty5').split(',')
const output = resolve(process.env.VIEWER_CPU_REPORT || '/private/tmp/viewer-cpu.json')
const variants = [ { name: 'baseline', batch: 250000, edges: true }, { name: 'batch125k', batch: 125000, edges: true }, { name: 'batch62k', batch: 62500, edges: true }, { name: 'edges-off', batch: 250000, edges: false }, ...(candidatePath ? [{ name: 'parser', batch: 250000, edges: true, parser: true }] : []) ].filter(v => !process.env.VIEWER_CPU_VARIANTS || process.env.VIEWER_CPU_VARIANTS.split(',').includes(v.name))
if (!Number.isInteger(cycles) || cycles < 1 || projects.some(p => !models[p]) || !variants.length) throw new Error('Invalid experiment options')
const files = [...['modelLoading.ts','meshStream.ts','meshGeometry.ts','loadWork.ts','types.ts'].map(n => resolve(sourceRoot,n)), ...(candidatePath ? [candidatePath] : []), 'bim-main/frontend/package-lock.json', ...['server.mjs','viewer.mjs','format-audit.mjs','benchmark.mjs','index.html'].map(n => 'bim-data/experiments/viewer-cpu/'+n)]
const hashes = () => Object.fromEntries(files.map(f => [f, createHash('sha256').update(readFileSync(resolve(root,f))).digest('hex')]))
const parserHashes = { baseline: createHash('sha256').update(readFileSync(resolve(sourceRoot,'meshStream.ts'))).digest('hex'), candidate: candidatePath ? createHash('sha256').update(readFileSync(candidatePath)).digest('hex') : null }
if (variants.some(v=>v.name==='baseline') && variants.some(v=>v.name==='parser') && parserHashes.baseline === parserHashes.candidate) throw new Error('Baseline and candidate parsers are identical; freeze the original baseline with VIEWER_CPU_BASELINE_REF')
const report = { startedAt: new Date().toISOString(), conditions: [ 'Preloaded Blob; fixture fetch, database and network excluded from measured load.', 'Current ModelLoading and xeokit; isolated bare viewer omits React publication/UI work. Three frames after commit approximate first usable view; not app end-to-end.', 'GeometryExcludingYield subtracts cooperative wait wall time; it is not exclusive sampled CPU. JSON.parse and SDK calls are synchronous elapsed time. preFinalize may nest inside finalize.', 'createMesh includes automatic SDK layer finalization and edge generation. edges-off injects empty edgeIndices and disables edges; diagnostic changes visible output.', 'Renderer RSS omits GPU process. Blob remains resident; heap/backing values include fixture storage where Chrome attributes it.', 'New page/context per trial; variant order rotates by cycle. Host apps may still cause variation. Finite trials are not a memory-leak proof.' ], host: { platform: os.platform(), release: os.release(), cpu: os.cpus()[0].model, cores: os.cpus().length, totalMemoryBytes: os.totalmem() }, cycles, variants, projects, models, sourceHashes: hashes(), trials: [], errors: [] }
report.sourceRef = sourceRef
report.parserHashes = parserHashes
mkdirSync(dirname(output), { recursive: true }); const save = () => writeFileSync(output, JSON.stringify(report,null,2)+'\n')
let browser, server
try {
  for (const project of projects) { const hash = createHash('sha256'); for await (const chunk of createReadStream(models[project].path)) hash.update(chunk); models[project].sha256 = hash.digest('hex') }
  server = await startServer()
  browser = await chromium.launch({ executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless: true })
  report.chrome = browser.version(); const system = await browser.newBrowserCDPSession(); report.graphics = await system.send('SystemInfo.getInfo')
  const memory = async cdp => {
    await cdp.send('HeapProfiler.collectGarbage'); const heap = await cdp.send('Runtime.getHeapUsage')
    const { processInfo } = await system.send('SystemInfo.getProcessInfo'); const ids = processInfo.filter(p => p.type === 'renderer').map(p => p.id)
    const rss = ids.length ? execFileSync('ps',['-o','rss=','-p',ids.join(',')],{encoding:'utf8'}).trim().split(/\s+/).reduce((sum,n) => sum+Number(n)*1024,0) : 0
    return { ...heap, rendererRssBytes: rss }
  }
  for (const project of projects) for (let cycle = 0; cycle < cycles; cycle++) for (let offset = 0; offset < variants.length; offset++) {
    const config = variants[(offset+cycle)%variants.length]
    const trialClock = { wall: Date.now(), monotonic: performance.now() }
    const row = { project, cycle: cycle+1, variant: config.name, startedAt: new Date().toISOString(), hostLoad: os.loadavg() }; report.trials.push(row); save()
    const context = await browser.newContext({ viewport: { width:1512,height:982 } }); const page = await context.newPage(); const cdp = await context.newCDPSession(page)
    page.on('pageerror', error => report.errors.push({ project, variant: config.name, message: error.message }))
    await page.route('**/*', route => new URL(route.request().url()).origin === 'http://127.0.0.1:8025' && ['GET','HEAD'].includes(route.request().method()) ? route.continue() : route.abort())
    const timer = setTimeout(() => { row.timeout = true; save(); void browser.close() }, 240000)
    row.rssSamples = []; let sampleBusy = false
    const sampleTimer = setInterval(async () => {
      const clockDiscontinuity = (Date.now()-trialClock.wall)-(performance.now()-trialClock.monotonic)
      if (Math.abs(clockDiscontinuity) > 3000 || Date.now()-trialClock.wall > 240000) { row.clockDiscontinuityMs = clockDiscontinuity; row.timeout = true; save(); void browser.close(); return }
      if (sampleBusy) return; sampleBusy = true
      try { const {processInfo} = await system.send('SystemInfo.getProcessInfo'); const ids = processInfo.filter(p=>p.type==='renderer').map(p=>p.id); if(ids.length) row.rssSamples.push({at:new Date().toISOString(),bytes:execFileSync('ps',['-o','rss=','-p',ids.join(',')],{encoding:'utf8'}).trim().split(/\s+/).reduce((s,n)=>s+Number(n)*1024,0)}) } catch {} finally { sampleBusy = false }
    }, 1000)
    try {
      await page.goto('http://127.0.0.1:8025'); await page.waitForFunction(() => window.bench)
      row.preload = await page.evaluate(({project,config}) => bench.preload(project,config), {project,config})
      row.preloadMemory = await memory(cdp)
      if (process.env.VIEWER_CPU_PROFILE === '1') { await cdp.send('Profiler.enable'); await cdp.send('Profiler.setSamplingInterval', { interval: 1000 }); await cdp.send('Profiler.start') }
      let inputTimer, pendingInput = Promise.resolve(), inputBusy = false
      if (process.env.VIEWER_CPU_INPUT === '1') {
        row.inputAttempts = 0; row.inputCompleted = 0; row.skippedInputTicks = 0
        inputTimer = setInterval(() => {
          if (inputBusy) { row.skippedInputTicks++; return }; inputBusy = true; row.inputAttempts++
          pendingInput = cdp.send('Input.dispatchMouseEvent', { type: 'mousePressed', x: 80, y: 58, button: 'left', clickCount: 1 }).then(() => cdp.send('Input.dispatchMouseEvent', { type: 'mouseReleased', x: 80, y: 58, button: 'left', clickCount: 1 })).then(() => { row.inputCompleted++ }).catch(error => { (row.inputErrors ??= []).push(error.message) }).finally(() => { inputBusy = false })
        }, 50)
      }
      try { row.result = await page.evaluate(project => bench.run(project), project) }
      finally { clearInterval(inputTimer); await pendingInput }
      if (process.env.VIEWER_CPU_INPUT === '1') row.input = await page.evaluate(() => bench.finishInput())
      if (process.env.VIEWER_CPU_PROFILE === '1') { const {profile} = await cdp.send('Profiler.stop'); const profilePath = output.replace(/\.json$/, '')+`-${project}-${cycle+1}-${config.name}.cpuprofile`; writeFileSync(profilePath,JSON.stringify(profile)); row.profilePath = profilePath }
      if (process.env.VIEWER_FORMAT_AUDIT === '1') row.format = await page.evaluate(() => bench.auditFormat())
      row.loadedMemory = await memory(cdp); row.orbit = await page.evaluate(() => bench.orbit()); row.pick = await page.evaluate(() => bench.pick())
      if (cycle === 0) { row.screenshot = output.replace(/\.json$/, '')+`-${project}-${config.name}.png`; await page.screenshot({path: row.screenshot}) }
      row.passed = row.result.objects === (project === 'sixty5' ? 22703 : 1034) && !!row.pick
      if (row.format) row.passed &&= row.format.parity && row.format.objects === row.result.objects
      if (row.input) row.passed &&= row.input.eventTimingSupported && row.input.handledClicks > 0 && row.input.handledClicks === row.inputCompleted && !row.inputErrors?.length
      console.log(JSON.stringify({ project, cycle: cycle+1, variant: config.name, loadMs: row.result.loadMs, readyMs: row.result.readyMs, heartbeatMaxMs: row.result.heartbeat.maxMs, createMeshMs: row.result.phases.createMesh.totalMs, createMeshMaxMs: row.result.phases.createMesh.maxMs, orbit: row.orbit, input: row.input && { handled:row.input.handledClicks, observed:row.input.observedInteractions, p95ObservedMs:row.input.durationP95ObservedMs, maxMs:row.input.durationMaxMs }, rss: row.loadedMemory.rendererRssBytes, passed: row.passed }))
    } finally { clearTimeout(timer); clearInterval(sampleTimer); row.trialWallMs = Date.now()-trialClock.wall; row.trialMonotonicMs = performance.now()-trialClock.monotonic; row.clockDiscontinuityMs = row.trialWallMs-row.trialMonotonicMs; if (Math.abs(row.clockDiscontinuityMs)>3000 || row.timeout) row.passed = false; row.peakSampledRendererRssBytes = Math.max(0,...row.rssSamples.map(s=>s.bytes)); await context.close(); save() }
  }
  report.sourcesUnchanged = JSON.stringify(report.sourceHashes) === JSON.stringify(hashes())
  report.passed = report.sourcesUnchanged && !report.errors.length && report.trials.every(row => row.passed)
} catch (error) { report.failure = error.stack; report.passed = false; console.error(error.stack) }
finally { await browser?.close(); await server?.close(); report.finishedAt = new Date().toISOString(); save(); console.log(output) }
if (!report.passed) process.exitCode = 1
