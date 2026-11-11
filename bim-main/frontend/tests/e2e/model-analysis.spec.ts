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
      '/api/v1/capabilities': { modelAnalysis: true, drawingToModel: true, devEndpoints: false },
      '/api/v1/buildings': [workspace.building], '/api/v1/buildings/analysis-building/workspace': workspace,
      '/api/v1/buildings/analysis-building/proposals': [],
      '/api/v1/buildings/analysis-building/jobs': workspace.jobs,
    }
    if (!(path in responses)) { errors.push(`Unexpected API: ${path}`); await route.abort(); return }
    await route.fulfill({ json: responses[path] })
  })
  await page.route('**/src/workspace/viewports/WorkspaceTabHost.tsx*', route => route.fulfill({ contentType: 'application/javascript',
    body: 'export function WorkspaceTabHost(props) { return "Testvisare " + JSON.stringify({ restoreLocation: props.restoreLocation }); }' }))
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

for (const legacy of [false, true]) test(`godkänt IFC-fynd öppnar rätt objekt och röd markör (${legacy ? 'äldre' : 'nytt'})`, async ({ page }) => {
  const errors: string[] = []; const modelRequests: string[] = []
  const location = { kind: 'model', modelVersionId: 'pipes-a', indexGenerationId: 'pipes-old', objectId: 'pipe', point: [40, 2, -10], visibleModelVersionIds: ['pipes-a'], filters: {} }
  const source = { kind: 'model', documentId: 'pipes', versionId: 'pipes-a', indexGenerationId: 'pipes-old', objectId: 'pipe' }
  const issue = { id: 'finding', title: 'Rörfynd', description: 'Kontrollera anslutningen.', status: 'open', entityRevision: 1, sources: [source], attachments: [], location: legacy ? null : location, analysisLocation: legacy ? location : null }
  const proposal = { id: 'proposal', title: issue.title, description: issue.description, status: 'pending', proposalType: 'issue', location, sources: [source], entityRevision: 1 }
  const workspace = { building: { id: 'placement', name: 'Placeringsprov' }, levels: [], documents: [], conversations: [], jobs: [], issues: legacy ? [issue] : [] as typeof issue[],
    models: [{ id: 'architecture', title: 'Arkitektur', discipline: 'A', currentVersionId: 'arch-a', versions: [{ id: 'arch-a', revision: 'A', status: 'ready', indexGenerationId: 'arch-gen' }] },
      { id: 'pipes', title: 'Rörmodell', discipline: 'VS', currentVersionId: 'pipes-a', versions: [{ id: 'pipes-a', revision: 'A', status: 'ready', indexGenerationId: 'pipes-new' }] }] }
  const mesh = (pipe: boolean) => ({ id: pipe ? 'pipe' : 'wall', name: pipe ? 'Rätt rör' : 'Fel vägg', type: pipe ? 'IfcPipeSegment' : 'IfcWall',
    positions: pipe ? [39.99, 1.99, -10, 40.01, 1.99, -10, 40.01, 2.01, -10, 39.99, 2.01, -10] : [-2, 0, 0, 2, 0, 0, 2, 4, 0, -2, 4, 0], indices: [0, 1, 2, 0, 2, 3] })
  page.on('pageerror', error => errors.push(error.message))
  await page.addInitScript(() => { localStorage.setItem('bim.buildingId', 'placement'); localStorage.setItem('bim.libraryOpen', 'true') })
  await page.route('**/auth/session', route => route.fulfill({ json: { required: false, authenticated: true } }))
  await page.route('**/api/v1/**', async route => {
    const url = new URL(route.request().url()); const path = url.pathname
    if (path.includes('/model-versions/')) {
      modelRequests.push(url.pathname + url.search)
      const pipe = path.includes('pipes-a')
      await route.fulfill({ json: { format: 'mesh-json', indexGenerationId: pipe ? 'pipes-old' : 'arch-gen', levels: [], objects: [mesh(pipe)] } }); return
    }
    if (path.endsWith('/proposals/proposal/accept')) {
      workspace.issues = [issue]
      await route.fulfill({ json: { ...proposal, status: 'accepted', issueId: issue.id } }); return
    }
    const responses: Record<string, unknown> = {
      '/api/v1/capabilities': { modelAnalysis: true, devEndpoints: false },
      '/api/v1/buildings': [workspace.building], '/api/v1/buildings/placement/workspace': workspace,
      '/api/v1/buildings/placement/proposals': [proposal], '/api/v1/issues/finding': issue,
    }
    if (!(path in responses)) { errors.push(`Unexpected API: ${path}`); await route.abort(); return }
    await route.fulfill({ json: responses[path] })
  })
  await page.goto('/')
  await expect(page.locator('.wb-model .wb-viewport-footer')).toContainText('1 objekt', { timeout: 45000 })
  if (legacy) {
    await page.getByRole('tab', { name: /Problem/ }).click()
    await page.locator('.issue-library-row').filter({ hasText: 'Rörfynd' }).click()
  } else {
    await page.getByRole('button', { name: 'Granska underlag', exact: true }).click()
    await page.getByRole('button', { name: 'Godkänn', exact: true }).click()
    await expect(page.getByRole('dialog')).toHaveCount(0)
  }
  await expect(page.getByRole('complementary', { name: 'Valt problem' })).toContainText('Rörfynd')
  await expect(page.locator('.wb-model-pin.selected')).toHaveAttribute('aria-label', 'Rörfynd')
  await expect(page.locator('.wb-model-pin.selected')).toBeVisible()
  await expect.poll(() => page.locator('.wb-model-pin.selected').evaluate(element => element.style.left)).not.toBe('')
  await expect.poll(async () => {
    const pin = await page.locator('.wb-model-pin.selected').boundingBox(); const canvas = await page.locator('.wb-model-canvas').boundingBox()
    return !!pin && !!canvas && pin.x >= canvas.x && pin.y >= canvas.y && pin.x + pin.width <= canvas.x + canvas.width && pin.y + pin.height <= canvas.y + canvas.height
  }).toBe(true)
  await page.waitForTimeout(700) // Let the camera flight finish before visual inspection.
  await expect(page.locator('.wb-model')).toContainText('Rätt rör')
  expect(modelRequests.some(path => {
    const url = new URL(path, 'http://localhost')
    return url.pathname === '/api/v1/model-versions/pipes-a/manifest' && url.searchParams.get('generationId') === 'pipes-old'
  })).toBe(true)
  expect(modelRequests.some(path => path.includes('pipes-new'))).toBe(false)
  await page.screenshot({ path: `/private/tmp/bim-analysis-placement-${legacy ? 'legacy' : 'new'}.png` })
  expect(errors).toEqual([])
})
