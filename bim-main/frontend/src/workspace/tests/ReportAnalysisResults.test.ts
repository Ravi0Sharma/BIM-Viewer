import { Children, createElement, isValidElement, type ReactNode } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import { ReportAnalysisResults } from '../components/ReportAnalysisResults'
import type { Job } from '../types'

const render = (jobs: Job[]) => renderToStaticMarkup(createElement(ReportAnalysisResults, { jobs, onSource: () => {} }))
const source = { documentId: 'report', versionId: 'revision-a', indexGenerationId: 'old-generation', page: 1 }
const reportAnalysis = {
  method: 'openai-structured-review',
  coverage: {
    totalBlocks: 42, reviewedBlocks: 40, omittedBlocks: 2, truncatedBlocks: 1,
    totalCharacters: 82000, reviewedCharacters: 71000, omittedCharacters: 11000, complete: false,
    documents: [{ documentId: 'report', versionId: 'revision-a', indexGenerationId: 'old-generation', title: 'Sparad rapport', revision: 'A',
      totalPages: 4, totalBlocks: 42, reviewedBlocks: 40, totalCharacters: 82000, reviewedCharacters: 71000,
      pages: [
        { page: 1, totalBlocks: 39, reviewedBlocks: 39, totalCharacters: 70000, reviewedCharacters: 70000, status: 'reviewed', source,
          blocks: [{ source: { ...source, chunkId: 'first-block' }, totalCharacters: 1000, reviewedCharacters: 1000 }] },
        { page: 2, totalBlocks: 2, reviewedBlocks: 1, totalCharacters: 11000, reviewedCharacters: 1000, status: 'partial', textSource: 'ocr', ocr: { status: 'ready' }, source: { ...source, page: 2 },
          blocks: [{ source: { ...source, page: 2, chunkId: 'last-reviewed', excerpt: 'Blockets identifierande början.' }, totalCharacters: 10000, reviewedCharacters: 1000,
            reviewedExcerpt: 'Exakt text som skickades till AI.\nRadbrytningen bevaras.', omittedPreview: 'Här börjar texten som aldrig skickades till AI.' },
            { source: { ...source, page: 2, chunkId: 'omitted' }, totalCharacters: 1000, reviewedCharacters: 0, reviewedExcerpt: null, omittedPreview: 'Helt utelämnat blocks början.' }] },
        { page: 3, totalBlocks: 1, reviewedBlocks: 0, totalCharacters: 1000, reviewedCharacters: 0, status: 'omitted', source: { ...source, page: 3 }, blocks: [] },
        { page: 4, totalBlocks: 0, reviewedBlocks: 0, totalCharacters: 0, reviewedCharacters: 0, status: 'no-text', textSource: 'none', ocr: { status: 'unavailable', reason: 'language-data-unavailable' }, source: { ...source, page: 4 }, blocks: [] },
      ] }],
  },
  limits: { maxBlocks: 40, maxCharactersPerBlock: 1800, maxFindings: 50, maxFindingsPerBlock: null },
  findingsTruncated: true, limitations: ['Blockräknare kan inkludera överlappande text.'],
}

describe('saved report analysis coverage', () => {
  it('keeps summary counts visible and leaves omitted receipt text out of the DOM until requested', () => {
    const html = render([{ id: 'summary', type: 'report-analysis', status: 'succeeded', result: { reportAnalysis: { ...reportAnalysis, detailsOmitted: true } } }])
    expect(html).toContain('40 av 42 textblock')
    expect(html).toContain('71000 av 82000 tecken')
    expect(html).toContain('Visa granskat underlag')
    expect(html).not.toContain('old-generation')
    expect(html).not.toContain('Text som skickades till AI')
    expect(html).not.toContain('Exakt text som skickades till AI.')
    expect(html).not.toContain('Granskade sidor (0)')
  })

  it('shows reviewed and omitted input, page groups and exact revision even without findings', () => {
    const html = render([{ id: 'saved', type: 'report-analysis', status: 'succeeded', result: { reportAnalysis } }])
    for (const text of ['40 av 42 textblock', '71000 av 82000 tecken', '2 block helt utelämnade', '1 block avkortade', '11000 tecken utelämnade',
      'Ofullständig täckning', 'Granskade sidor (1)', 'Delvis granskade sidor (1)', 'Utelämnade sidor (1)', 'Sidor utan text (1)',
      'revision A', 'old-generation', '1000/10000 tecken granskade', '0/1000 tecken granskade', 'Högst 1800 tecken per block',
      'Fyndgränsen nådd; fler fynd kan ha utelämnats', 'Blockräknare kan inkludera överlappande text.', 'Inga fynd innebär inte',
      'endast de första 1000 tecknen; resten utelämnade', 'Källblock: last-reviewed', 'OCR-text · kan innehålla felläsningar.', 'OCR: otillgänglig · språkdata saknas']) expect(html).toContain(text)
  })

  it('labels local review as keywords, never implies AI or whole-document verification', () => {
    const html = render([{ id: 'local', type: 'report-analysis', status: 'succeeded', result: { reportAnalysis: {
      ...reportAnalysis, method: 'local-keyword-review', findingsTruncated: false,
      coverage: { ...reportAnalysis.coverage, complete: true },
      limits: { maxBlocks: null, maxCharactersPerBlock: null, maxFindings: 100, maxFindingsPerBlock: 5 },
    } } }])
    expect(html).toContain('Lokal nyckelordsgranskning · inte AI')
    expect(html).toContain('Alla indexerade textblock granskades i sin helhet.')
    expect(html).toContain('Ingen blockgräns.')
    expect(html).toContain('Högst 100 fynd totalt och 5 per block.')
    expect(html).not.toContain('Fyndgränsen nådd')
    expect(html).not.toContain('Text som skickades till AI')
    expect(html).not.toContain('Exakt text som skickades till AI.')
  })

  it('shows full long-report coverage with limits per part rather than total caps', () => {
    const html = render([{ id: 'long', type: 'report-analysis', status: 'succeeded', result: { reportAnalysis: {
      ...reportAnalysis, batches: { total: 3, completed: 3 },
      coverage: { ...reportAnalysis.coverage, totalBlocks: 43, reviewedBlocks: 43, totalCharacters: 86000, reviewedCharacters: 86000, omittedCharacters: 0, omittedBlocks: 0, truncatedBlocks: 0, complete: true },
      limits: { maxBlocks: null, maxCharactersPerBlock: null, maxFindings: null, maxFindingsPerBlock: null,
        maxBlocksPerBatch: 40, maxCharactersPerSegment: 1800, maxFindingsPerBatch: 50, maxConcurrentBatches: 3 },
    } } }])
    for (const text of ['43 av 43 textblock', '86000 av 86000 tecken', '3 av 3 delar klara', 'All indexerad text har behandlats i automatiska delar.',
      'Ingen blockgräns.', 'Ingen teckengräns per block.', 'Ingen total fyndgräns.', 'högst 40 textsegment per del', 'högst 1800 tecken per segment',
      'Långa textblock fortsätter i nästa segment.', 'Högst 50 fynd per del.', 'Fyndgränsen nådd i minst en del']) expect(html).toContain(text)
    expect(html).not.toContain('Högst null')
    expect(html).not.toContain('Högst 40 textblock.')
    expect(html).not.toContain('Högst 50 fynd.')
  })

  it.each(['running', 'failed', 'cancelled'])('shows %s part progress without presenting a whole report', status => {
    const html = render([{ id: 'partial', type: 'report-analysis', status, error: 'Del 3 misslyckades', result: {
      reportProgress: { totalBatches: 3, completedBatches: 2 }, reportAnalysis,
    } }])
    expect(html).toContain('2 av 3 delar klara')
    expect(html).not.toContain('40 av 42 textblock')
    expect(html).not.toContain('Text som skickades till AI')
    if (status === 'running') expect(html).toContain('Fynd publiceras först när alla delar är klara.')
    else {
      expect(html).toContain('Inget samlat analysresultat finns.')
      expect(html).toContain('Detta är delstatus, inte ett slutfört analysresultat.')
    }
  })

  it('shows exact submitted AI text separately from identifying and omitted previews', () => {
    const html = render([{ id: 'saved', type: 'report-analysis', status: 'succeeded', result: { reportAnalysis } }])
    expect(html).toContain('Text som skickades till AI</summary><p style="white-space:pre-wrap;overflow-wrap:anywhere">Exakt text som skickades till AI.\nRadbrytningen bevaras.</p>')
    expect(html).toContain('Blockets början (förhandsvisning)')
    expect(html).toContain('Blockets identifierande början.')
    expect(html).toContain('Utelämnad text (förhandsvisning)')
    expect(html).toContain('Början av 9000 utelämnade tecken. Förhandsvisningen visar högst 160 tecken.')
    expect(html).toContain('Här börjar texten som aldrig skickades till AI.')
    expect(html).toContain('Helt utelämnat blocks början.')
  })

  it.each([
    ['succeeded', 'sparad täckningsinformation saknas'], ['failed', 'misslyckades: Parserfel'],
    ['cancelled', 'avbröts'], ['running', 'pågår'], ['queued', 'väntar i kö'],
  ])('keeps %s distinct from pending coverage', (status, text) => {
    const html = render([{ id: status, type: 'report-analysis', status, error: 'Parserfel' }])
    expect(html).toContain(text)
    if (status === 'succeeded') expect(html).not.toContain('pågår')
  })

  it('ignores model and drawing jobs', () => {
    expect(render([{ id: 'model', type: 'model-analysis', status: 'succeeded' }, { id: 'drawing', type: 'drawing-to-model', status: 'succeeded' }])).toBe('')
  })

  it('opens the frozen block source including its generation and chunk identity', () => {
    const opened: unknown[] = []
    const tree = ReportAnalysisResults({ jobs: [{ id: 'saved', type: 'report-analysis', status: 'succeeded', result: { reportAnalysis } }], onSource: source => opened.push(source) })
    const visit = (node: ReactNode) => Children.forEach(node, child => {
      if (!isValidElement<{ children?: ReactNode; onClick?: () => void }>(child)) return
      if (child.type === 'button' && Children.toArray(child.props.children).join('') === 'Textblock 1 · sida 2') child.props.onClick?.()
      visit(child.props.children)
    })
    visit(tree)
    expect(opened).toEqual([{ ...source, page: 2, chunkId: 'last-reviewed', excerpt: 'Blockets identifierande början.' }])
  })
})
