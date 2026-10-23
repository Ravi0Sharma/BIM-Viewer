// Opt-in isolated local proof. Does not access the production API or database.
import { createRequire } from 'node:module'
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { resolve, dirname } from 'node:path'
import { execFileSync } from 'node:child_process'
import os from 'node:os'
import { createHash } from 'node:crypto'

if (process.env.FRAGMENTS_BENCH !== '1') throw new Error('Set FRAGMENTS_BENCH=1')
const root = fileURLToPath(new URL('../../../', import.meta.url))
const require = createRequire(resolve(root, 'bim-main/frontend/package.json'))
const { chromium } = require('playwright')
const baseURL = process.env.FRAGMENTS_URL || 'http://127.0.0.1:8024'
const output = resolve(process.env.FRAGMENTS_REPORT || resolve(root, '.runtime/fragments/browser.json'))
const expected = JSON.parse(readFileSync(resolve(root, '.runtime/fragments/expected.json')))
const projects = (process.env.FRAGMENTS_PROJECTS || 'digital_hub,sixty5').split(',')
const cycles = Number(process.env.FRAGMENTS_CYCLES || 3)
if(!Number.isInteger(cycles) || cycles<3) throw new Error('At least3 cycles required')
const report = {
  cycles,
  startedAt: new Date().toISOString(), versions: JSON.parse(readFileSync(new URL('./package.json', import.meta.url))).dependencies,
  host: { platform: os.platform(), release: os.release(), cpus: os.cpus().map(c => c.model), totalMemoryBytes: os.totalmem() },
  conditions: ['Isolated bare Three.js viewer, headless installed Chrome, 1512x982, pixel ratio1, no shadows. Not an identical rendering workload to the full xeokit app.', 'Whole compressed .frag fetched before worker load. No HTTP range streaming. Conversion time excluded from browser ready time.', 'ready means setup + awaited update(true) + two animation frames; only currently needed tiles are rendered. Not proof all triangles resident.', 'Renderer RSS sampled each second includes dedicated worker heaps but excludes GPU/driver process. Main-thread CDP heap alone omits worker memory. Finite repetitions are not a leak guarantee.', 'Original IFC SHA, full geometry GUID inventory and eight independent world-bounds samples per model tested separately.'],
  thresholds: { loadMs: 180000, heartbeatGapMs: 2000, retainedRendererGrowthBytes: 128 * 1024 ** 2 },
  phases: [], samples: [], models: [], errors: [], requests: [],
  sourceHashes: Object.fromEntries(['viewer.mjs','benchmark.mjs','package-lock.json'].map(name => [name, createHash('sha256').update(readFileSync(new URL(name, import.meta.url))).digest('hex')])),
}
const save = () => { mkdirSync(dirname(output), { recursive:true }); writeFileSync(output,JSON.stringify(report,null,2)+'\n') }
let browser, page, cdp, browserCDP, phase='setup', sampling=false, busy=false
async function sample() {
  if (!sampling || busy) return
  busy=true
  try {
    const {processInfo}=await browserCDP.send('SystemInfo.getProcessInfo')
    const ids=processInfo.filter(p=>p.type==='renderer').map(p=>p.id)
    const values=ids.length ? execFileSync('ps',['-o','rss=','-p',ids.join(',')],{encoding:'utf8'}).trim().split(/\s+/).map(Number) : []
    report.samples.push({phase,at:new Date().toISOString(),rendererRssBytes:values.reduce((a,b)=>a+b*1024,0),hostLoad:os.loadavg()})
  } catch(error) { report.rssError=error.message }
  finally {busy=false}
}
async function measure(name, action) {
  phase=name
  await page.evaluate(()=>bench.resetHeartbeat())
  const row={name,startedAt:new Date().toISOString()}; report.phases.push(row);save()
  const start=Date.now()
  const timeout=setTimeout(()=>{report.failure=`Timeout at ${name}`;save();void browser.close()},180000)
  try {
    row.result=await action()
    row.elapsedMs=Date.now()-start
    row.state=await page.evaluate(()=>bench.summary())
    await cdp.send('HeapProfiler.collectGarbage')
    row.mainThreadHeap=await cdp.send('Runtime.getHeapUsage')
    await sample();row.rendererRssBytes=report.samples.at(-1)?.rendererRssBytes
    row.passed=row.elapsedMs<=report.thresholds.loadMs && row.state.maxHeartbeatGapMs<=report.thresholds.heartbeatGapMs && !row.state.errors.length
    console.log(JSON.stringify({name,elapsedMs:row.elapsedMs,rss:row.rendererRssBytes,passed:row.passed,result:row.result}))
    return row
  } catch(error) {row.error=error.message;row.passed=false;throw error}
  finally {clearTimeout(timeout);save()}
}
async function load(id) {return page.evaluate(id=>bench.load(id),id)}
async function remove(id) {return page.evaluate(id=>bench.remove(id),id)}
async function inspect(id) {
  const truth=expected.models.find(m=>m.key===id)
  const data=await page.evaluate(({id,truth})=>bench.inspect(id,truth),{id,truth})
  data.versionId=truth.versionId;data.generationId=truth.generationId;data.originalSha256=truth.sha256
  report.models.push(data);save()
}
try {
  browser=await chromium.launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless:true})
  report.chromeVersion=browser.version();browserCDP=await browser.newBrowserCDPSession()
  report.graphics=await browserCDP.send('SystemInfo.getInfo')
  const context=await browser.newContext({viewport:{width:1512,height:982}})
  page=await context.newPage();cdp=await context.newCDPSession(page)
  page.on('pageerror',e=>report.errors.push({phase,message:e.message}))
  page.on('response',response=>{if(response.url().endsWith('.frag'))report.requests.push({phase,url:response.url(),status:response.status(),bytes:response.headers()['content-length']})})
  await page.route('**/*',route=>{
    const req=route.request(),url=req.url()
    if(new URL(url).origin!==new URL(baseURL).origin || !['GET','HEAD'].includes(req.method())) {
      report.errors.push({phase,message:`Blocked request ${req.method()} ${url}`});return route.abort()
    }
    return route.continue()
  })
  await page.goto(baseURL);await page.waitForFunction(()=>window.bench)
  report.settings=await page.evaluate(()=>bench.settings)
  sampling=true;const timer=setInterval(()=>void sample(),1000);timer.unref()
  for(const project of projects) {
    const arc=`${project}-arc`,vs=`${project}-plumbing`,vent=`${project}-ventilation`
    await measure(`${project}:initial-arc`,()=>load(arc));await inspect(arc)
    if(project==='digital_hub') {
      const section = await page.evaluate(sample=>bench.section('digital_hub-arc', sample, true),expected.models.find(m=>m.key===arc).samples[0])
      writeFileSync(output.replace(/\.json$/,'')+'-section.svg',section.svg)
      delete section.svg;report.section=section;save()
      if(section.maxPlaneErrorMetres>0.01)throw new Error('Section world-plane error exceeds 1cm')
    }
    await measure(`${project}:pick`,()=>page.evaluate(()=>bench.pick()))
    if(!report.phases.at(-1).result) throw new Error(`No surface pick for ${project}`)
    await measure(`${project}:remove-initial`,()=>remove(arc))
    for(let cycle=1;cycle<=cycles;cycle++) {
      await measure(`${project}:${cycle}:plumbing`,()=>load(vs));if(cycle===1)await inspect(vs)
      await measure(`${project}:${cycle}:remove-plumbing`,()=>remove(vs))
      await measure(`${project}:${cycle}:architecture`,()=>load(arc))
      await measure(`${project}:${cycle}:add-plumbing`,()=>load(vs))
      if(project==='sixty5') {await measure(`${project}:${cycle}:add-ventilation`,()=>load(vent));if(cycle===1)await inspect(vent)}
      await measure(`${project}:${cycle}:orbit`,()=>page.evaluate(()=>bench.orbit(5000)))
      if(cycle===cycles) await page.screenshot({path:output.replace(/\.json$/,'')+`-${project}.png`})
      await measure(`${project}:${cycle}:return-architecture`,async()=>{
        if(project==='sixty5')await remove(vent)
        return remove(vs)
      })
      await measure(`${project}:${cycle}:cancel-worker`,async()=>{
        await page.evaluate(id=>{window.loadOutcome=null;void bench.load(id).then(value=>window.loadOutcome={resolved:true,value},error=>window.loadOutcome={rejected:true,name:error.name,message:error.message})},vs)
        await page.waitForFunction(()=>bench.pending()?.phase==='worker',{},{timeout:10000})
        const cancelled=await page.evaluate(()=>bench.cancel())
        await page.waitForFunction(()=>window.loadOutcome!==null,{},{timeout:30000})
        const outcome=await page.evaluate(()=>window.loadOutcome)
        const state=await page.evaluate(()=>bench.summary())
        if(!outcome.rejected || state.registryIds.includes(vs) || !state.registryIds.includes(arc))throw new Error('Cancellation did not preserve architecture and remove staged model')
        return {cancelled,outcome}
      })
      await measure(`${project}:${cycle}:clear`,()=>page.evaluate(()=>bench.clear()))
    }
  }
  report.retention=projects.map(project=>{
    const rows=report.phases.filter(p=>p.name.startsWith(`${project}:`)&&p.name.endsWith(':return-architecture'))
    const growth=rows.at(-1).rendererRssBytes-rows[0].rendererRssBytes
    return {project,rendererRssBytes:rows.map(r=>r.rendererRssBytes),growthBytes:growth,lastThreeGrowthBytes:rows.at(-1).rendererRssBytes-rows.at(-3).rendererRssBytes,passed:rows.length===cycles && growth<=report.thresholds.retainedRendererGrowthBytes}
  })
  report.passed=report.phases.every(p=>p.passed)&&report.retention.every(r=>r.passed)&&!report.errors.length
  report.sourcesUnchanged=Object.entries(report.sourceHashes).every(([name,hash])=>createHash('sha256').update(readFileSync(new URL(name,import.meta.url))).digest('hex')===hash)
  report.passed &&= report.sourcesUnchanged
} catch(error) {report.failure=error.stack;report.passed=false;console.error(error.message)}
finally {
  sampling=false;report.finishedAt=new Date().toISOString()
  report.peakSampledRendererRssBytes=Math.max(0,...report.samples.map(s=>s.rendererRssBytes))
  save();await browser?.close();console.log(output)
}
if(!report.passed)process.exitCode=1
