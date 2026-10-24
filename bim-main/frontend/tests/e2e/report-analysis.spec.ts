import { expect, test } from '@playwright/test'

test('äldre rapportgranskning visar sparad begränsad täckning och öppnar rätt revision', async ({ page }) => {
  const requests: unknown[] = []; const errors: string[] = []
  const source = { documentId: 'report', versionId: 'report-a', indexGenerationId: 'saved-generation', page: 2 }
  const reportAnalysis = {
    method: 'openai-structured-review',
    coverage: { totalBlocks: 42, reviewedBlocks: 40, omittedBlocks: 2, truncatedBlocks: 1, totalCharacters: 82000, reviewedCharacters: 71000, omittedCharacters: 11000, complete: false,
      documents: [{ documentId: 'report', versionId: 'report-a', indexGenerationId: 'saved-generation', title: 'OVK-rapport', revision: 'A', totalPages: 4,
        totalBlocks: 42, reviewedBlocks: 40, totalCharacters: 82000, reviewedCharacters: 71000,
        pages: [
          { page: 1, status: 'reviewed', totalBlocks: 39, reviewedBlocks: 39, totalCharacters: 70000, reviewedCharacters: 70000, source: { ...source, page: 1 }, blocks: [] },
          { page: 2, status: 'partial', totalBlocks: 2, reviewedBlocks: 1, totalCharacters: 11000, reviewedCharacters: 1000, source,
            blocks: [{ source: { ...source, chunkId: 'reviewed-prefix', excerpt: 'Identifierande blockstart.' }, totalCharacters: 10000, reviewedCharacters: 1000,
              reviewedExcerpt: 'EXAKT AI-TEXT\nmed bevarad radbrytning.', omittedPreview: 'UTELÄMNAD DEL efter AI-texten.' },
              { source: { ...source, chunkId: 'omitted-block' }, totalCharacters: 1000, reviewedCharacters: 0, reviewedExcerpt: null, omittedPreview: 'HELT UTELÄMNAT BLOCK.' }] },
          { page: 3, status: 'omitted', totalBlocks: 1, reviewedBlocks: 0, totalCharacters: 1000, reviewedCharacters: 0, source: { ...source, page: 3 }, blocks: [] },
          { page: 4, status: 'no-text', totalBlocks: 0, reviewedBlocks: 0, totalCharacters: 0, reviewedCharacters: 0, source: { ...source, page: 4 }, blocks: [] },
        ] }],
    }, limits: { maxBlocks: 40, maxCharactersPerBlock: 1800, maxFindings: 50, maxFindingsPerBlock: null }, findingsTruncated: true,
    limitations: ['Textblock kan överlappa. Bildinnehåll granskades inte.'],
  }
  const workspace = { building: { id: 'report-coverage', name: 'Rapportprov' }, levels: [], issues: [], conversations: [], models: [],
    jobs: [{ id: 'saved-analysis', type: 'report-analysis', status: 'succeeded', result: { reportAnalysis } }] as unknown[],
    documents: [{ id: 'report', title: 'OVK-rapport', kind: 'report', discipline: 'V', currentVersionId: 'report-b',
      versions: ['a', 'b'].map(letter => ({ id: `report-${letter}`, documentId: 'report', revision: letter.toUpperCase(), filename: `report-${letter}.pdf`, pageCount: 4, status: 'ready', indexStatus: 'ready', indexGenerationId: `${letter}-current-generation` })) }] }
  page.on('pageerror', error => errors.push(error.message))
  await page.addInitScript(() => { localStorage.setItem('bim.buildingId', 'report-coverage'); localStorage.setItem('bim.libraryOpen', 'false') })
  await page.route('**/auth/session', route => route.fulfill({ json: { required: false, authenticated: true } }))
  await page.route('**/api/v1/**', async route => {
    const path = new URL(route.request().url()).pathname
    if (path.endsWith('/analysis-jobs') && route.request().method() === 'POST') {
      requests.push(route.request().postDataJSON())
      const job = { id: 'queued-analysis', type: 'report-analysis', status: 'queued' }; workspace.jobs.push(job)
      await route.fulfill({ status: 202, json: job }); return
    }
    const responses: Record<string, unknown> = {
      '/api/v1/capabilities': { aiMode: 'openai', reportAnalysis: 'openai-structured-review', modelAnalysis: true, devEndpoints: false },
      '/api/v1/buildings': [workspace.building], '/api/v1/buildings/report-coverage/workspace': workspace,
      '/api/v1/buildings/report-coverage/proposals': [], '/api/v1/buildings/report-coverage/jobs': workspace.jobs,
    }
    if (!(path in responses)) { errors.push(`Unexpected API: ${path}`); await route.abort(); return }
    await route.fulfill({ json: responses[path] })
  })
  await page.route('**/src/workspace/viewports/WorkspaceTabHost.tsx*', route => route.fulfill({ contentType: 'application/javascript',
    body: 'export function WorkspaceTabHost(props) { return "Testvisare " + JSON.stringify(props.tab); }' }))
  await page.goto('/')
  await page.getByRole('button', { name: 'Granska underlag', exact: true }).click()
  const dialog = page.getByRole('dialog')
  await expect(dialog).toContainText('AI granskar all indexerad text i valda revisioner')
  await expect(dialog).toContainText('Högst 50 fynd per del, ingen gemensam fyndgräns för rapporten.')
  await expect(dialog.locator('.analysis-note')).not.toContainText('de första 40')
  const results = dialog.getByRole('region', { name: 'Resultat från rapportanalys' })
  await expect(results).toContainText('40 av 42 textblock granskade')
  await expect(results).toContainText('71000 av 82000 tecken granskade')
  await expect(results).toContainText('2 block helt utelämnade, 1 block avkortade')
  await expect(results).toContainText('Fyndgränsen nådd; fler fynd kan ha utelämnats')
  await expect(dialog).toContainText('Inga förslag ännu')
  await dialog.getByLabel('OVK-rapport').check()
  await dialog.getByRole('button', { name: 'Starta analys' }).click()
  await expect(results).toContainText('väntar i kö')
  expect(requests).toEqual([{ versionIds: ['report-b'], type: 'report' }])
  await results.getByText('Gränser och begränsningar', { exact: true }).click()
  await expect(results).toContainText('Högst 40 textblock.')
  await expect(results).toContainText('Högst 50 fynd.')
  await expect(results).toContainText('Bildinnehåll granskades inte.')
  await results.locator('summary').filter({ hasText: /^OVK-rapport · revision A/ }).click()
  await expect(results).toContainText('saved-generation')
  for (const name of ['Granskade sidor (1)', 'Utelämnade sidor (1)', 'Sidor utan text (1)']) await expect(results.getByText(name, { exact: true })).toBeVisible()
  await results.getByText('Delvis granskade sidor (1)', { exact: true }).click()
  await results.getByText('Textblock på sida 2 (2)', { exact: true }).click()
  await expect(results).toContainText('1000/10000 tecken granskade')
  await expect(results).toContainText('0/1000 tecken granskade')
  await results.getByText('Text som skickades till AI', { exact: true }).click()
  await expect(results.getByText('EXAKT AI-TEXT\nmed bevarad radbrytning.', { exact: true })).toBeVisible()
  await results.getByText('Utelämnad text (förhandsvisning)', { exact: true }).first().click()
  await expect(results.getByText('UTELÄMNAD DEL efter AI-texten.', { exact: true })).toBeVisible()
  await expect(results).toContainText('Början av 9000 utelämnade tecken')
  await page.setViewportSize({ width: 390, height: 844 })
  expect(await dialog.evaluate(element => element.scrollWidth <= element.clientWidth)).toBe(true)
  await results.getByRole('button', { name: 'Textblock 1 · sida 2', exact: true }).click()
  await expect(dialog).toHaveCount(0)
  await expect(page.getByLabel('Aktiv dokumentrevision', { exact: true })).toHaveValue('report-a')
  await expect(page.getByRole('tabpanel').filter({ visible: true })).toContainText('"page":2')
  expect(errors).toEqual([])
})

test('lång rapport visar delstatus, fel utan helhetsresultat och full täckning efter lyckad körning', async ({ page }) => {
  const errors: string[] = []; const receiptRequests: string[] = []; let workspaceReads = 0
  const source = { documentId: 'long-report', versionId: 'long-a', indexGenerationId: 'long-generation', page: 1 }
  const text = 'Långt textblock. '.repeat(125)
  const blocks = Array.from({ length: 43 }, (_, index) => ({ source: { ...source, chunkId: `block-${index}`, excerpt: text.slice(0, 160) },
    totalCharacters: text.length, reviewedCharacters: text.length, reviewedExcerpt: text, omittedPreview: '' }))
  const reportAnalysis = { method: 'openai-structured-review', batches: { total: 3, completed: 3 },
    coverage: { totalBlocks: 43, reviewedBlocks: 43, omittedBlocks: 0, truncatedBlocks: 0,
      totalCharacters: text.length * 43, reviewedCharacters: text.length * 43, omittedCharacters: 0, complete: true,
      documents: [{ documentId: source.documentId, versionId: source.versionId, indexGenerationId: source.indexGenerationId, title: 'Lång rapport', revision: 'A', totalPages: 1,
        totalBlocks: 43, reviewedBlocks: 43, totalCharacters: text.length * 43, reviewedCharacters: text.length * 43,
        pages: [{ page: 1, status: 'reviewed', source, blocks, totalBlocks: 43, reviewedBlocks: 43, totalCharacters: text.length * 43, reviewedCharacters: text.length * 43, textSource: 'native' }] }],
    }, limits: { maxBlocks: null, maxCharactersPerBlock: null, maxFindings: null, maxFindingsPerBlock: null,
      maxBlocksPerBatch: 40, maxCharactersPerSegment: 1800, maxFindingsPerBatch: 50, maxConcurrentBatches: 3 },
    findingsTruncated: false, limitations: ['Texten har granskats i flera överlappande delar.'],
  }
  const job = { id: 'long-job', type: 'report-analysis', status: 'running', error: null as string | null,
    result: { reportProgress: { totalBatches: 3, completedBatches: 2 } } as Record<string, unknown> }
  const workspace = { building: { id: 'long-coverage', name: 'Långrapportprov' }, levels: [], issues: [], conversations: [], models: [], jobs: [job],
    documents: [{ id: 'long-report', title: 'Lång rapport', kind: 'report', discipline: 'V', currentVersionId: 'long-a', versions: [{ id: 'long-a', documentId: 'long-report', revision: 'A', filename: 'long.pdf', pageCount: 1, status: 'ready', indexStatus: 'ready' }] }] }
  page.on('pageerror', error => errors.push(error.message))
  await page.addInitScript(() => { localStorage.setItem('bim.buildingId', 'long-coverage'); localStorage.setItem('bim.libraryOpen', 'false') })
  await page.route('**/auth/session', route => route.fulfill({ json: { required: false, authenticated: true } }))
  await page.route('**/api/v1/**', async route => {
    const path = new URL(route.request().url()).pathname
    if (path === '/api/v1/jobs/retried-job') {
      receiptRequests.push(path)
      if (receiptRequests.length === 1) { await route.fulfill({ status: 503, json: { detail: 'Underlaget kunde inte hämtas just nu.' } }); return }
      await route.fulfill({ json: { id: 'retried-job', type: 'report-analysis', status: 'succeeded', result: { reportAnalysis } } }); return
    }
    if (path === '/api/v1/buildings/long-coverage/workspace') workspaceReads++
    const responses: Record<string, unknown> = {
      '/api/v1/capabilities': { aiMode: 'openai', reportAnalysis: 'openai-structured-review', devEndpoints: false },
      '/api/v1/buildings': [workspace.building], '/api/v1/buildings/long-coverage/workspace': workspace,
      '/api/v1/buildings/long-coverage/proposals': [], '/api/v1/buildings/long-coverage/jobs': workspace.jobs,
    }
    if (!(path in responses)) { errors.push(`Unexpected API: ${path}`); await route.abort(); return }
    await route.fulfill({ json: responses[path] })
  })
  await page.route('**/src/workspace/viewports/WorkspaceTabHost.tsx*', route => route.fulfill({ contentType: 'application/javascript', body: 'export function WorkspaceTabHost() { return "Testvisare"; }' }))
  await page.goto('/')
  await page.getByRole('button', { name: 'Granska underlag', exact: true }).click()
  const dialog = page.getByRole('dialog'); const results = dialog.getByRole('region', { name: 'Resultat från rapportanalys' })
  await expect(results).toContainText('2 av 3 delar klara')
  await expect(results).toContainText('Fynd publiceras först när alla delar är klara.')
  await expect(results).not.toContainText('textblock granskade')
  job.status = 'failed'; job.error = 'Del 3 misslyckades'
  await dialog.getByRole('button', { name: 'Uppdatera', exact: true }).click()
  await expect(results).toContainText('Rapportanalysen misslyckades: Del 3 misslyckades')
  await expect(results).toContainText('2 av 3 delar klara')
  await expect(results).toContainText('Inget samlat analysresultat finns.')
  await expect(results).not.toContainText('textblock granskade')
  workspace.jobs.push({ id: 'retried-job', type: 'report-analysis', status: 'succeeded', error: null,
    result: { reportAnalysis: { ...reportAnalysis, detailsOmitted: true, coverage: { ...reportAnalysis.coverage, documents: [] } } } })
  await dialog.getByRole('button', { name: 'Uppdatera', exact: true }).click()
  await expect(results).toContainText('3 av 3 delar klara')
  await expect(results).toContainText('43 av 43 textblock granskade')
  await expect(results).toContainText(`${text.length * 43} av ${text.length * 43} tecken granskade`)
  await results.getByText('Gränser och begränsningar', { exact: true }).click()
  await expect(results).toContainText('Ingen total fyndgräns.')
  await expect(results).toContainText('Högst 50 fynd per del.')
  await expect(results).not.toContainText('Högst null')
  await expect(results.getByText('Text som skickades till AI', { exact: true })).toHaveCount(0)
  await expect(results.getByRole('button', { name: 'Visa granskat underlag', exact: true })).toBeVisible()
  const readsBefore = workspaceReads
  await dialog.getByRole('button', { name: 'Uppdatera', exact: true }).click()
  await expect.poll(() => workspaceReads).toBeGreaterThan(readsBefore)
  expect(receiptRequests).toEqual([])
  await results.getByRole('button', { name: 'Visa granskat underlag', exact: true }).click()
  await expect(results.getByRole('alert')).toHaveText('Underlaget kunde inte hämtas just nu.')
  expect(receiptRequests).toHaveLength(1)
  await expect(results).toContainText('43 av 43 textblock granskade')
  await results.getByRole('button', { name: 'Försök igen', exact: true }).click()
  await expect(results.locator('summary').filter({ hasText: /^Lång rapport · revision A/ })).toBeVisible()
  expect(receiptRequests).toHaveLength(2)
  const readsBeforeCache = workspaceReads
  await dialog.getByRole('button', { name: 'Uppdatera', exact: true }).click()
  await expect.poll(() => workspaceReads).toBeGreaterThan(readsBeforeCache)
  await expect(results.locator('summary').filter({ hasText: /^Lång rapport · revision A/ })).toBeVisible()
  expect(receiptRequests).toHaveLength(2)
  await results.locator('summary').filter({ hasText: /^Lång rapport · revision A/ }).click()
  await expect(results).toContainText('Indexgeneration: long-generation')
  await results.getByText('Granskade sidor (1)', { exact: true }).click()
  await results.getByText('Textblock på sida 1 (43)', { exact: true }).click()
  await results.getByText('Text som skickades till AI', { exact: true }).last().click()
  await expect(results.getByText(text, { exact: true }).last()).toBeVisible()
  await expect(results.getByText('Utelämnad text (förhandsvisning)', { exact: true })).toHaveCount(0)
  await page.setViewportSize({ width: 390, height: 844 })
  expect(await dialog.evaluate(element => element.scrollWidth <= element.clientWidth)).toBe(true)
  expect(errors).toEqual([])
})
