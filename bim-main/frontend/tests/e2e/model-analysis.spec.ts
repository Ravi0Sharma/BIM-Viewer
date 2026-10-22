import { expect, test } from '@playwright/test'

test('modellanalys väljer IFC, visar täckning och öppnar exakt fyndkälla', async ({ page }) => {
  const requests: unknown[] = []; const errors: string[] = []
  const source = { kind: 'model', documentId: 'model', versionId: 'model-a', indexGenerationId: 'gen-a', objectId: 'pipe', excerpt: 'Geometrisk observation' }
  const result = { summary: { clashCount: 1, surfaceContactCount: 0, pipeCount: 2, portGapCount: 0, returnedFindings: 1, truncated: true },
    coverage: { complete: false, analyzedProducts: 2, eligibleProducts: 3, models: [{ title: 'Rörmodell', versionId: 'model-a', analyzedProducts: 2, eligibleProducts: 3, missingGeometry: 1, excludedFromManifest: 0, pipeSegmentsMeasured: 1, unconnectedPipePorts: 1 }] },
    limitations: ['Ingen geodetisk samordning verifierad.'], pipeMeasurements: [{ source, lengthMetres: 2, absoluteSlopePercent: 1.2, flowDirectionKnown: false }] }
  const workspace = { building: { id: 'analysis-building', name: 'Geometriprov' }, levels: [], issues: [], conversations: [], jobs: [] as unknown[],
    models: [{ id: 'model', title: 'Rörmodell', discipline: 'VS', currentVersionId: 'model-a', versions: [{ id: 'model-a', revision: 'A', filename: 'pipes.ifc', status: 'ready', indexStatus: 'ready', indexGenerationId: 'gen-a' }] }],
    documents: [{ id: 'pdf', title: 'Rapport', kind: 'report', discipline: 'V', currentVersionId: 'pdf-a', versions: [{ id: 'pdf-a', revision: 'A', filename: 'report.pdf', status: 'ready', indexStatus: 'ready', pageCount: 1 }] }] }
  page.on('pageerror', error => errors.push(error.message))
  await page.addInitScript(() => { localStorage.setItem('bim.buildingId', 'analysis-building'); localStorage.setItem('bim.libraryOpen', 'false') })
  await page.route('**/auth/session', route => route.fulfill({ json: { required: false, authenticated: true } }))
  await page.route('**/api/v1/**', async route => {
    const path = new URL(route.request().url()).pathname
    if (path.endsWith('/analysis-jobs') && route.request().method() === 'POST') {
      requests.push(route.request().postDataJSON())
      const job = { id: 'analysis-job', type: 'model-analysis', status: 'succeeded', result: { analysis: result } }
      workspace.jobs = [job]
      await route.fulfill({ status: 202, json: job }); return
    }
    const responses: Record<string, unknown> = {
      '/api/v1/capabilities': { aiMode: 'sources', modelAnalysis: true, drawingToModel: true, devEndpoints: false },
      '/api/v1/buildings': [workspace.building], '/api/v1/buildings/analysis-building/workspace': workspace,
      '/api/v1/buildings/analysis-building/proposals': [],
      '/api/v1/buildings/analysis-building/jobs': workspace.jobs,
    }
    if (!(path in responses)) { errors.push(`Unexpected API: ${path}`); await route.abort(); return }
    await route.fulfill({ json: responses[path] })
  })
  await page.route('**/src/workspace/viewports/ViewportHost.tsx*', route => route.fulfill({ contentType: 'application/javascript',
    body: 'export function ViewportHost(props) { return "Testvisare " + JSON.stringify({ restoreLocation: props.restoreLocation }); }' }))
  await page.goto('/')
  await page.getByRole('button', { name: 'Granska underlag', exact: true }).click()
  const dialog = page.getByRole('dialog')
  await dialog.getByLabel('Rapport').check()
  await dialog.getByLabel('Analystyp').selectOption('model-analysis')
  await expect(dialog.getByRole('button', { name: 'Starta analys' })).toBeDisabled()
  await expect(dialog.getByLabel('Rapport')).toHaveCount(0)
  await dialog.getByLabel('Rörmodell').check()
  await dialog.getByLabel('Kollisionstolerans (mm)').fill('3')
  await dialog.getByRole('button', { name: 'Starta analys' }).click()
  await expect(dialog.getByRole('region', { name: 'Resultat från modellanalys' })).toContainText('Ofullständig täckning')
  await expect(dialog).toContainText('Fyndlistan är avkortad')
  expect(requests).toEqual([{ versionIds: ['model-a'], type: 'model-analysis', parameters: { toleranceMetres: 0.003 } }])
  await dialog.getByText('Underlag och begränsningar', { exact: true }).click()
  await expect(dialog).toContainText('Ingen geodetisk samordning verifierad.')
  await dialog.getByText('Rörmätningar (1)', { exact: true }).click()
  await expect(dialog).toContainText('1.20 %')
  await page.setViewportSize({ width: 390, height: 844 })
  expect(await dialog.evaluate(element => element.scrollWidth <= element.clientWidth)).toBe(true)
  await dialog.getByRole('button', { name: /pipe/ }).click()
  await expect(dialog).toHaveCount(0)
  await expect(page.locator('#pane-model')).toContainText('"indexGenerationId":"gen-a"')
  await expect(page.locator('#pane-model')).toContainText('"objectId":"pipe"')
  expect(errors).toEqual([])
})
