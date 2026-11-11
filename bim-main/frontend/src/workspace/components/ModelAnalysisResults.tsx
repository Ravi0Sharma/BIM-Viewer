import { sourceLabel, type Job, type Model, type ModelSource } from '../types'

type Analysis = {
  summary: { clashCount: number; surfaceContactCount: number; pipeCount: number; portGapCount: number; returnedFindings: number; truncated: boolean }
  coverage: { complete: boolean; analyzedProducts: number; eligibleProducts: number; models: {
    versionId: string; title: string; analyzedProducts: number; eligibleProducts: number
    missingGeometry: number; excludedFromManifest: number; pipeSegmentsMeasured: number; unconnectedPipePorts: number
  }[] }
  limitations: string[]
  pipeMeasurementsTruncated?: boolean
  pipeMeasurements?: { source: ModelSource; method?: string; lengthMetres: number; absoluteSlopePercent: number | null; flowDirectionKnown: boolean }[]
}

export function ModelAnalysisResults({ jobs, models, onSource }: { jobs: Job[]; models: Model[]; onSource: (source: ModelSource) => void }) {
  const analyses = jobs.filter(job => job.type === 'model-analysis')
  if (!analyses.length) return null
  return <section aria-label="Resultat från modellanalys">
    <h3>Modellanalyser</h3>
    {analyses.map(job => {
      const report = (job.result as { analysis?: Analysis } | undefined)?.analysis
      const rechecks = (job.result as { issueRechecks?: { issueId: string; title: string; label: string; reason: string }[] } | undefined)?.issueRechecks ?? []
      return <article className="proposal-card" key={job.id}>
        {job.status === 'succeeded' && rechecks.length > 0 && <div><h4>Återkontroll av befintliga ärenden</h4><ul>{rechecks.map(item => <li key={item.issueId}><strong>{item.title} · {item.label}</strong><p>{item.reason}</p></li>)}</ul><p>Beläggen finns i ärendets kontrollhistorik.</p></div>}
        {!report ? <p>{job.status === 'failed' ? `Analysen misslyckades: ${job.error ?? 'Okänt fel'}` : job.status === 'cancelled' ? 'Analysen avbröts.' : 'Analys pågår. Uppdatera för resultat.'}</p> : <>
          <p><strong>{report.summary.clashCount} geometriska överlappningar · {report.summary.surfaceContactCount} osäkra ytträffar · {report.summary.pipeCount} rörobjekt · {report.summary.portGapCount} portavvikelser</strong></p>
          <p>{report.coverage.analyzedProducts} av {report.coverage.eligibleProducts} valbara objekt analyserade. {report.coverage.complete ? 'Geometrin för urvalet kunde analyseras.' : 'Ofullständig täckning.'} {report.summary.truncated && `Fyndlistan är avkortad till ${report.summary.returnedFindings} förslag.`} Inga fynd innebär inte att byggnaden är felfri.</p>
          <details><summary>Underlag och begränsningar</summary>
            <ul>{report.coverage.models.map(model => <li key={model.versionId}>{model.title}: {model.analyzedProducts}/{model.eligibleProducts} objekt; {model.missingGeometry} utan analyserbar geometri, {model.excludedFromManifest} utanför visningsindex. {model.pipeSegmentsMeasured} rör med mätbar lutning, {model.unconnectedPipePorts} portar utan modellerad anslutning.</li>)}</ul>
            <ul>{report.limitations.map((text, index) => <li key={index}>{text}</li>)}</ul>
          </details>
          {!!report.pipeMeasurements?.length && <details><summary>Rörmätningar ({report.pipeMeasurements.length})</summary>
            <p>Absolut geometrisk lutning. Flödesriktning och föreskrivet fall måste granskas separat.</p>
            {report.pipeMeasurementsTruncated && <p>Mätlistan är avkortad till de första {report.pipeMeasurements.length} rören.</p>}
            <ul>{report.pipeMeasurements.map((item, index) => <li key={index}>
              <button className="text-button" onClick={() => onSource(item.source)}>{sourceLabel(item.source, [], models)}</button>
              {' · '}{item.lengthMetres.toFixed(3)} m {item.method === 'ifc-port-origins' ? 'mellan portar' : 'längs rak axel'} · {item.absoluteSlopePercent === null ? 'lodrätt / ingen horisontell lutning' : `${item.absoluteSlopePercent.toFixed(2)} %`}
            </li>)}</ul>
          </details>}
        </>}
      </article>
    })}
  </section>
}
