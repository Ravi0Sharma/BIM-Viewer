import { useEffect, useRef, useState } from 'react'
import * as api from '../api'
import { type DocumentSource, type Job } from '../types'

type ReportPage = {
  page: number; totalBlocks: number; reviewedBlocks: number; totalCharacters: number; reviewedCharacters: number
  status: 'reviewed' | 'partial' | 'omitted' | 'no-text'; source: DocumentSource
  textSource?: 'native' | 'ocr' | 'none' | null; ocr?: { status?: string; reason?: string } | null
  blocks: { source: DocumentSource; totalCharacters: number; reviewedCharacters: number; reviewedExcerpt?: string | null; omittedPreview?: string }[]
}
type ReportAnalysis = {
  method: 'openai-structured-review' | 'local-keyword-review'
  coverage: {
    totalBlocks: number; reviewedBlocks: number; omittedBlocks: number; truncatedBlocks: number
    totalCharacters: number; reviewedCharacters: number; omittedCharacters: number; complete: boolean
    documents: {
      documentId: string; versionId: string; indexGenerationId: string; title: string; revision: string
      extractionMetadataKnown?: boolean
      totalPages: number; pages: ReportPage[]; totalBlocks: number; reviewedBlocks: number; totalCharacters: number; reviewedCharacters: number
    }[]
  }
  limits: {
    maxBlocks: number | null; maxCharactersPerBlock: number | null; maxFindings: number | null; maxFindingsPerBlock: number | null
    maxBlocksPerBatch?: number; maxCharactersPerSegment?: number; maxFindingsPerBatch?: number; maxConcurrentBatches?: number
  }
  batches?: { total: number; completed: number }
  findingsTruncated: boolean; limitations: string[]; detailsOmitted?: boolean
}

const pageGroups: { status: ReportPage['status']; label: string }[] = [
  { status: 'reviewed', label: 'Granskade sidor' }, { status: 'partial', label: 'Delvis granskade sidor' },
  { status: 'omitted', label: 'Utelämnade sidor' }, { status: 'no-text', label: 'Sidor utan text' },
]
const ocrStatus: Record<string, string> = { ready: 'klar', 'no-text': 'ingen text hittad', disabled: 'avstängd', unavailable: 'otillgänglig', failed: 'misslyckades' }
const ocrReason: Record<string, string> = { disabled: 'OCR avstängd', 'language-data-unavailable': 'språkdata saknas', 'page-too-large': 'sidan är för stor', 'ocr-failed': 'OCR-fel' }

function reportDocuments(report: ReportAnalysis, onSource: (source: DocumentSource) => void) {
  return report.coverage.documents.map(document => <details key={`${document.versionId}:${document.indexGenerationId}`}>
    <summary>{document.title} · revision {document.revision} · {document.reviewedBlocks}/{document.totalBlocks} block · {document.reviewedCharacters}/{document.totalCharacters} tecken</summary>
    <p>{document.totalPages} sidor i den sparade revisionen. Indexgeneration: <span style={{ overflowWrap: 'anywhere' }}>{document.indexGenerationId}</span>.</p>
    {document.extractionMetadataKnown === false && <p>Extraktionsmetadata saknas. Extraktionens täckning är okänd.</p>}
    {pageGroups.map(group => {
      const pages = document.pages.filter(page => page.status === group.status)
      return <details key={group.status}><summary>{group.label} ({pages.length})</summary>
        {pages.length > 0 && <ul>{pages.map(page => <li key={page.page}>
          <button className="text-button" onClick={() => onSource(page.source)}>Sida {page.page} · {document.title} · revision {document.revision}</button>
          {' · '}{page.reviewedBlocks}/{page.totalBlocks} block · {page.reviewedCharacters}/{page.totalCharacters} tecken
          <p>{page.textSource === 'ocr' ? 'OCR-text · kan innehålla felläsningar.' : page.textSource === 'native' ? 'Text från PDF.' : page.textSource === 'none' ? 'Ingen indexerad text.' : 'Textursprung okänt.'}
            {page.ocr?.status && page.ocr.status !== 'not-needed' && <> OCR: {ocrStatus[page.ocr.status] ?? page.ocr.status}{page.ocr.reason && ` · ${ocrReason[page.ocr.reason] ?? page.ocr.reason}`}.</>}</p>
          {!!page.blocks?.length && <details><summary>Textblock på sida {page.page} ({page.blocks.length})</summary>
            <ul>{page.blocks.map((block, index) => <li key={block.source.chunkId ?? index}>
              <button className="text-button" onClick={() => onSource(block.source)}>Textblock {index + 1} · sida {page.page}</button>
              {' · '}{block.reviewedCharacters}/{block.totalCharacters} tecken granskade
              {block.reviewedCharacters > 0 && block.reviewedCharacters < block.totalCharacters && ` · endast de första ${block.reviewedCharacters} tecknen; resten utelämnade`}
              {block.reviewedCharacters === 0 && ' · helt utelämnat'}
              {block.source.chunkId && <p style={{ overflowWrap: 'anywhere' }}>Källblock: {block.source.chunkId}</p>}
              {block.source.excerpt && <details><summary>Blockets början (förhandsvisning)</summary><p style={{ whiteSpace: 'pre-wrap', overflowWrap: 'anywhere' }}>{block.source.excerpt}</p></details>}
              {report.method === 'openai-structured-review' && block.reviewedExcerpt && <details><summary>Text som skickades till AI</summary><p style={{ whiteSpace: 'pre-wrap', overflowWrap: 'anywhere' }}>{block.reviewedExcerpt}</p></details>}
              {block.omittedPreview && <details><summary>Utelämnad text (förhandsvisning)</summary>
                <p>Början av {block.totalCharacters - block.reviewedCharacters} utelämnade tecken. Förhandsvisningen visar högst 160 tecken.</p>
                <p style={{ whiteSpace: 'pre-wrap', overflowWrap: 'anywhere' }}>{block.omittedPreview}</p>
              </details>}
            </li>)}</ul>
          </details>}
        </li>)}</ul>}
      </details>
    })}
  </details>)
}

function LazyReportDetails({ jobId, onSource }: { jobId: string; onSource: (source: DocumentSource) => void }) {
  const [report, setReport] = useState<ReportAnalysis | null>(null)
  const [busy, setBusy] = useState(false); const [error, setError] = useState('')
  const request = useRef<AbortController | null>(null)
  useEffect(() => () => request.current?.abort(), [])
  const load = async () => {
    setBusy(true); setError(''); request.current = new AbortController()
    try {
      const job = await api.getJob(jobId, request.current.signal)
      const receipt = (job.result as { reportAnalysis?: ReportAnalysis } | undefined)?.reportAnalysis
      if (job.status !== 'succeeded' || !receipt || receipt.detailsOmitted) throw new Error('Det sparade underlaget är inte tillgängligt. Försök igen.')
      setReport(receipt)
    } catch (cause) { if ((cause as Error).name !== 'AbortError') setError((cause as Error).message) }
    finally { setBusy(false) }
  }
  return report ? <>{reportDocuments(report, onSource)}</> : <div>
    <button className="button small" disabled={busy} onClick={load}>{busy ? 'Hämtar granskat underlag…' : error ? 'Försök igen' : 'Visa granskat underlag'}</button>
    {error && <p className="inline-error" role="alert">{error}</p>}
  </div>
}

export function ReportAnalysisResults({ jobs, onSource }: { jobs: Job[]; onSource: (source: DocumentSource) => void }) {
  const analyses = jobs.filter(job => job.type === 'report-analysis')
  if (!analyses.length) return null
  return <section aria-label="Resultat från rapportanalys">
    <h3>Rapportanalyser</h3>
    {analyses.map(job => {
      const result = job.result as { reportAnalysis?: ReportAnalysis; reportProgress?: { totalBatches: number; completedBatches: number } } | undefined
      const report = job.status === 'succeeded' ? result?.reportAnalysis : undefined
      const progress = result?.reportProgress
      return <article className="proposal-card" key={job.id}>
        {!report ? <p>{job.status === 'succeeded' ? 'Analysen är avslutad, men sparad täckningsinformation saknas. Granskat och utelämnat underlag är okänt.'
          : job.status === 'failed' ? `Rapportanalysen misslyckades: ${job.error ?? 'Okänt fel'}. Inget samlat analysresultat finns. Fynd publiceras först när alla delar är klara.`
          : job.status === 'cancelled' ? 'Rapportanalysen avbröts. Inget samlat analysresultat finns. Fynd publiceras först när alla delar är klara.'
          : job.status === 'queued' ? 'Rapportanalysen väntar i kö. Uppdatera för resultat.' : 'Rapportanalys pågår. Uppdatera för resultat.'}</p> : <>
          <p><strong>{report.method === 'openai-structured-review' ? 'AI-granskning av rapporttext' : 'Lokal nyckelordsgranskning · inte AI'}</strong></p>
          {report.batches && <p>{report.batches.completed} av {report.batches.total} delar klara. All indexerad text har behandlats i automatiska delar.</p>}
          <p>{report.coverage.reviewedBlocks} av {report.coverage.totalBlocks} textblock granskade; {report.coverage.reviewedCharacters} av {report.coverage.totalCharacters} tecken granskade.
            {' '}{report.coverage.omittedBlocks} block helt utelämnade, {report.coverage.truncatedBlocks} block avkortade; {report.coverage.omittedCharacters} tecken utelämnade.
            {' '}{report.coverage.complete ? 'Alla indexerade textblock granskades i sin helhet.' : 'Ofullständig täckning.'}</p>
          <p>Inga fynd innebär inte att rapporten är felfri. Texttäckning bevisar inte att bilder, tabeller eller hela dokumentets innehåll har granskats.</p>
          {report.findingsTruncated && <p role="status">{report.limits.maxFindingsPerBatch ? 'Fyndgränsen nådd i minst en del; fler fynd kan ha utelämnats.' : 'Fyndgränsen nådd; fler fynd kan ha utelämnats.'}</p>}
          <details><summary>Gränser och begränsningar</summary>
            <p>{report.limits.maxBlocks === null ? 'Ingen blockgräns.' : `Högst ${report.limits.maxBlocks} textblock.`}
              {' '}{report.limits.maxCharactersPerBlock === null ? 'Ingen teckengräns per block.' : `Högst ${report.limits.maxCharactersPerBlock} tecken per block.`}
              {' '}{report.limits.maxFindings === null ? 'Ingen total fyndgräns.' : `Högst ${report.limits.maxFindings} fynd${report.limits.maxFindingsPerBlock === null ? '.' : ` totalt och ${report.limits.maxFindingsPerBlock} per block.`}`}</p>
            {report.limits.maxBlocksPerBatch && <p>All indexerad text delas automatiskt: högst {report.limits.maxBlocksPerBatch} textsegment per del, högst {report.limits.maxCharactersPerSegment} tecken per segment. Långa textblock fortsätter i nästa segment.</p>}
            {report.limits.maxFindingsPerBatch && <p>Högst {report.limits.maxFindingsPerBatch} fynd per del. Ingen gemensam gräns för hela rapporten.</p>}
            <ul>{report.limitations.map((text, index) => <li key={index}>{text}</li>)}</ul>
          </details>
          <p>Källknappar öppnar hela den sparade PDF-sidan. Sidans eller blockets öppning innebär inte att all text där granskades. Räknarna visar granskat texturval.</p>
          {report.detailsOmitted ? <LazyReportDetails jobId={job.id} onSource={onSource} /> : reportDocuments(report, onSource)}
        </>}
        {!report && progress && <p role="status">{progress.completedBatches} av {progress.totalBatches} delar klara. {job.status === 'running' || job.status === 'queued' ? 'Fynd publiceras först när alla delar är klara.' : 'Detta är delstatus, inte ett slutfört analysresultat.'}</p>}
      </article>
    })}
  </section>
}
