// Browser readback of six real meshes; aliases one fixture URL, no app API.
import { createRequire } from 'node:module'
import { readFileSync, writeFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { resolve } from 'node:path'
import { createHash } from 'node:crypto'

const root = fileURLToPath(new URL('../../../', import.meta.url))
const require = createRequire(resolve(root,'bim-main/frontend/package.json'))
const {chromium}=require('playwright')
const expected=JSON.parse(readFileSync(resolve(root,'.runtime/fragments/bridge-expected.json')))
const bytes=readFileSync(resolve(root,'.runtime/fragments/bridge.frag'))
const report={createdAt:new Date().toISOString(),artifactSha256:createHash('sha256').update(bytes).digest('hex'),method:'Playwright fulfills only digital_hub-arc.frag with six-object bridge artifact; existing measured viewer code unchanged.',errors:[]}
const browser=await chromium.launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless:true})
try {
  const page=await browser.newPage({viewport:{width:1512,height:982}})
  page.on('pageerror',e=>report.errors.push(e.message))
  await page.route('**/*',route=>{
    const request=route.request(),url=new URL(request.url())
    if(url.origin!=='http://127.0.0.1:8024'||!['GET','HEAD'].includes(request.method()))throw new Error('Unexpected request')
    if(url.pathname==='/digital_hub-arc.frag')return route.fulfill({body:bytes,contentType:'application/octet-stream'})
    return route.continue()
  })
  await page.goto('http://127.0.0.1:8024');await page.waitForFunction(()=>window.bench)
  report.load=await page.evaluate(()=>bench.load('digital_hub-arc'))
  report.readback=await page.evaluate(items=>bench.inspect('digital_hub-arc',{key:'bridge',samples:items}),expected.items)
  const guids=report.readback.guids
  report.identityPassed=guids.length===expected.items.length&&new Set(guids).size===guids.length&&expected.items.every(item=>guids.includes(item.guid))
  report.samples=expected.items.map(item=>{
    const got=report.readback.samples.find(s=>s.guid===item.guid)
    const delta=got?.bounds ? Math.max(...got.bounds.map((v,i)=>Math.abs(v-item.bounds[i]))) : Infinity
    return {guid:item.guid,maxBoundsDeltaMetres:delta,triangles:got?.triangles,expectedTriangles:item.triangleCount,passed:delta<=0.00001&&got.triangles===item.triangleCount}
  })
  report.pick=await page.evaluate(()=>bench.pick())
  await page.screenshot({path:resolve(root,'bim-data/reports/fragments-bridge.png')})
  report.cleared=await page.evaluate(()=>bench.clear())
  report.passed=report.identityPassed&&report.samples.every(s=>s.passed)&&!report.errors.length&&!report.cleared.registryIds.length&&report.cleared.renderer.geometries===0
  // Render the actual exported vector file for visual inspection.
  await page.setContent(readFileSync(resolve(root,'bim-data/reports/fragments-section.svg'),'utf8'))
  await page.screenshot({path:resolve(root,'bim-data/reports/fragments-section.png')})
} catch(error) {report.error=error.stack;report.passed=false}
finally {await browser.close();writeFileSync(resolve(root,'bim-data/reports/fragments-bridge-browser.json'),JSON.stringify(report,null,2)+'\n')}
console.log(JSON.stringify({passed:report.passed,samples:report.samples,pick:report.pick,error:report.error}))
if(!report.passed)process.exitCode=1
