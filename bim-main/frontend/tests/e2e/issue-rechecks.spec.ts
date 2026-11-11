import { expect, test } from '@playwright/test'

test('samma ärende visar tidigare och nya belägg, startar återkontroll och behåller exakta källor', async ({ page }) => {
  const errors: string[] = []; const requests: string[] = []
  const source = (revision: string) => ({ kind: 'model', documentId: 'model', versionId: `v-${revision}`, indexGenerationId: `g-${revision}`, objectId: 'wall' })
  const evidence = (revision: string, status: string, label: string) => ({ jobId: `job-${revision}`, createdAt: '2026-10-26T10:00:00Z',
    jobStatus: 'succeeded', status, label, reason: revision === 'A' ? 'Ursprungligt fynd.' : 'Exakt objektpar kontrollerat.',
    baseline: revision === 'A', sources: [source(revision)], findings: revision === 'A' ? [{ distanceMetres: .2, classification: 'protrusion' }] : [],
    sourceSnapshots: [{ versionId: `v-${revision}`, generationId: `g-${revision}` }] })
  const issue = { id: 'issue', title: 'Skärning vid väggen', description: 'Samma ärende över revisioner.', status: 'open', entityRevision: 1,
    location: null, sources: [source('A')], attachments: [], recheck: { status: 'reassess', label: 'Behöver ombedömas',
      reason: 'Revision B har inte kontrollerats.', canRecheck: true, currentVersions: [{ versionId: 'v-B', generationId: 'g-B' }],
      history: [evidence('A', 'persists', 'Kvarstår')] } }
  const workspace = { building: { id: 'rechecks', name: 'Återkontrollprov' }, levels: [], documents: [], conversations: [], jobs: [], issues: [issue],
    models: [{ id: 'model', title: 'Arkitektur', discipline: 'A', currentVersionId: 'v-B', versions: ['A', 'B'].map(revision => ({
      id: `v-${revision}`, revision, status: 'ready', indexStatus: 'ready', indexGenerationId: `g-${revision}`, filename: 'model.ifc',
    })) }] }
  page.on('pageerror', error => errors.push(error.message))
  await page.addInitScript(() => { localStorage.setItem('bim.buildingId', 'rechecks'); localStorage.setItem('bim.libraryOpen', 'true') })
  await page.route('**/auth/session', route => route.fulfill({ json: { required: false, authenticated: true } }))
  await page.route('**/api/v1/**', async route => {
    const path = new URL(route.request().url()).pathname
    if (path.endsWith('/issues/issue/rechecks') && route.request().method() === 'POST') {
      requests.push(path)
      issue.recheck = { ...issue.recheck, status: 'resolved', label: 'Åtgärdat', reason: 'Samma objektpar kontrollerades utan det tidigare fyndet.',
        history: [...issue.recheck.history, evidence('B', 'resolved', 'Åtgärdat')] }
      return route.fulfill({ status: 202, json: { id: 'job-B', type: 'model-analysis', status: 'succeeded' } })
    }
    const responses: Record<string, unknown> = {
      '/api/v1/capabilities': { modelAnalysis: true, devEndpoints: false }, '/api/v1/buildings': [workspace.building],
      '/api/v1/buildings/rechecks/workspace': workspace, '/api/v1/issues/issue': issue,
    }
    if (!(path in responses)) { errors.push(`Unexpected API: ${path}`); return route.abort() }
    return route.fulfill({ json: responses[path] })
  })
  await page.route('**/src/workspace/viewports/WorkspaceTabHost.tsx*', route => route.fulfill({ contentType: 'application/javascript',
    body: 'export function WorkspaceTabHost(props) { return "Testvisare " + JSON.stringify({ restoreLocation: props.restoreLocation }); }' }))
  await page.goto('/')
  await page.getByRole('tab', { name: /Problem/ }).click()
  await page.locator('.issue-library-row').filter({ hasText: issue.title }).click()
  const card = page.getByRole('complementary', { name: 'Valt problem' })
  const checks = card.getByRole('region', { name: 'Återkontroll mellan modellrevisioner' })
  await expect(checks).toContainText('Behöver ombedömas')
  await expect(checks).toContainText('Arkitektur · B')
  await checks.getByRole('button', { name: 'Kontrollera aktuella revisioner' }).click()
  await expect(checks).toContainText('Återkontroll · Åtgärdat')
  await expect(card.locator('.status-pill')).toContainText('Öppet')
  await checks.getByText('Kontrollhistorik (2)', { exact: true }).click()
  await expect(checks).toContainText('200.000 mm')
  await expect(checks).toContainText('generation g-A')
  await expect(checks).toContainText('generation g-B')
  await page.setViewportSize({ width: 390, height: 844 })
  await expect.poll(() => card.evaluate(element => element.scrollWidth <= element.clientWidth)).toBe(true)
  await page.screenshot({ path: '/private/tmp/bim-issue-rechecks-mobile.png', fullPage: true })
  await page.setViewportSize({ width: 1512, height: 982 })
  await page.screenshot({ path: '/private/tmp/bim-issue-rechecks-desktop.png', fullPage: true })
  await checks.getByRole('button', { name: 'Arkitektur · A · wall', exact: true }).click()
  await expect(page.locator('#pane-model')).toContainText('"indexGenerationId":"g-A"')
  expect(requests).toEqual(['/api/v1/issues/issue/rechecks'])
  expect(errors).toEqual([])
})
