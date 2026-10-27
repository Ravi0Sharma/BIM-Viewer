import { readFileSync } from 'node:fs'
const reports = process.argv.slice(2).map(path => JSON.parse(readFileSync(path)))
if (!reports.length) throw new Error('Pass one or more benchmark JSON reports')
const median = values => { const sorted = values.filter(Number.isFinite).sort((a,b)=>a-b); return sorted.length ? (sorted[Math.floor((sorted.length-1)/2)]+sorted[Math.floor(sorted.length/2)])/2 : null }
const quantile = (values,q) => [...values].sort((a,b)=>a-b)[Math.min(values.length-1,Math.floor(values.length*q))] ?? null
const groups = new Map()
for (const report of reports) for (const row of report.trials) if (row.result) {
  const key = `${row.project}:${row.variant}`; if (!groups.has(key)) groups.set(key,[]); groups.get(key).push(row)
}
const summary = [...groups].map(([key,rows])=>{
  const values = getter => rows.map(getter)
  const times = values(r=>r.result.loadMs), result = { key, trials:rows.length, passed:rows.every(r=>r.passed), loadMs:{median:median(times),min:Math.min(...times),max:Math.max(...times)}, readyMedianMs:median(values(r=>r.result.readyMs)), createMeshMedianMs:median(values(r=>r.result.phases.createMesh.totalMs)), heartbeatMaxMs:values(r=>r.result.heartbeat.maxMs), loadingFrameP95Ms:values(r=>r.result.frames.p95Ms), orbitP95Ms:values(r=>r.orbit.p95Ms), loadedHeapBackingMedianBytes:median(values(r=>r.loadedMemory.usedSize+r.loadedMemory.backingStorageSize)), loadedRendererRssMedianBytes:median(values(r=>r.loadedMemory.rendererRssBytes)), peakSampledRendererRssBytes:values(r=>r.peakSampledRendererRssBytes) }
  const inputRows = rows.filter(r=>r.input)
  if (inputRows.length) {
    const interactions = inputRows.flatMap(r=>r.input.interactions), handled = inputRows.reduce((n,r)=>n+r.input.handledClicks,0)
    result.input = { handled, observed:interactions.length, skippedInjectorTicks:inputRows.reduce((n,r)=>n+r.skippedInputTicks,0), unobservedBelowThresholdOrPending:handled-interactions.length, thresholdMs:16, durationP95ObservedMs:quantile(interactions.map(i=>i.duration),.95), durationMaxMs:Math.max(0,...interactions.map(i=>i.duration)), processingDelayP95ObservedMs:quantile(interactions.map(i=>i.processingDelay),.95), processingDelayMaxMs:Math.max(0,...interactions.map(i=>i.processingDelay)), limitation:'Observed-only percentiles; durations below16ms are censored. Different load durations expose different numbers of input attempts. Busy injector skips ticks (coordinated omission).' }
  }
  return result
})
console.log(JSON.stringify({reportsPassed:reports.every(r=>r.passed),sourceHashesUnchanged:reports.every(r=>r.sourcesUnchanged),summary},null,2))
