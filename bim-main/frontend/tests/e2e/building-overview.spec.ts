import { expect, test, type Page } from '@playwright/test'

// Route fixtures exercise the real app shell and overview without touching a backend.
// The viewer is a stub: actual WebGL/input and PDF persistence need separate regressions.
const levels = [{ id: 'floor-1', name: 'Plan 1' }, { id: 'floor-2', name: 'Plan 2' }]
const workspace = {
  building: { id: 'overview-building', name: 'Testbyggnad med tydligt ordnade underlag' }, levels,
  models: [{
    id: 'model-ark', title: 'Arkitektur med ett långt filnamn som måste kunna läsas även på telefon', discipline: 'A', levelId: null,
    currentVersionId: 'model-a', versions: [
      { id: 'model-a', documentId: 'model-ark', revision: 'A', filename: 'architecture-A.ifc', sequence: 1, status: 'ready', indexStatus: 'ready', indexGenerationId: 'generation-a', createdAt: '2026-10-22T10:00:00Z' },
      { id: 'model-b', documentId: 'model-ark', revision: 'B', filename: 'architecture-B.ifc', sequence: 2, status: 'failed', indexStatus: 'failed', indexGenerationId: null, createdAt: '2026-10-22T11:00:00Z' },
    ],
  }],
  documents: [
    { id: 'drawing-1', title: 'Planritning entré', kind: 'drawing', discipline: 'A', levelId: 'floor-1', currentVersionId: 'drawing-b', versions: [
      { id: 'drawing-a', documentId: 'drawing-1', revision: 'A', filename: 'historisk-entre.pdf', sequence: 1, pageCount: 2, status: 'ready', indexStatus: 'ready', indexGenerationId: 'drawing-gen-a', createdAt: '2026-10-22T10:00:00Z' },
      { id: 'drawing-b', documentId: 'drawing-1', revision: 'B', filename: 'entre-aktuell.pdf', sequence: 2, pageCount: 3, status: 'ready', indexStatus: 'ready', indexGenerationId: 'drawing-gen-b', createdAt: '2026-10-22T11:00:00Z' },
    ] },
    { id: 'drawing-2', title: 'Fasadritning', kind: 'drawing', discipline: 'A', levelId: 'floor-2', currentVersionId: 'facade-a', versions: [
      { id: 'facade-a', documentId: 'drawing-2', revision: 'A', filename: 'facade.pdf', sequence: 1, pageCount: 1, status: 'ready', indexStatus: 'ready', indexGenerationId: 'facade-gen-a', createdAt: '2026-10-22T10:00:00Z' },
    ] },
    { id: 'report-1', title: 'OVK-rapport', kind: 'report', discipline: 'V', levelId: null, currentVersionId: 'report-a', versions: [
      { id: 'report-a', documentId: 'report-1', revision: 'A', filename: 'ovk.pdf', sequence: 1, pageCount: 4, status: 'ready', indexStatus: 'failed', indexGenerationId: 'report-gen-a', createdAt: '2026-10-22T10:00:00Z' },
    ] },
  ],
  issues: [], conversations: [], jobs: [],
}

async function openFixture(page: Page) {
  const unexpectedRequests: string[] = []
  const pageErrors: string[] = []
  page.on('pageerror', error => pageErrors.push(error.message))
  page.on('console', message => { if (message.type() === 'error') pageErrors.push(message.text()) })
  await page.addInitScript(() => {
    localStorage.setItem('bim.buildingId', 'overview-building')
    localStorage.setItem('bim.libraryOpen', 'false')
  })
  await page.route('**/auth/**', async route => {
    if (route.request().method() !== 'GET' || new URL(route.request().url()).pathname !== '/auth/session') {
      unexpectedRequests.push(`${route.request().method()} ${route.request().url()}`)
      await route.abort(); return
    }
    await route.fulfill({ json: { required: false, authenticated: true } })
  })
  await page.route('**/api/v1/**', async route => {
    const request = route.request(); const path = new URL(request.url()).pathname
    const responses: Record<string, unknown> = {
      '/api/v1/capabilities': { aiMode: 'sources', drawingToModel: false, reportAnalysis: 'sources', devEndpoints: false },
      '/api/v1/buildings': [{ ...workspace.building, levels }],
      '/api/v1/buildings/overview-building/workspace': workspace,
    }
    if (request.method() !== 'GET' || !(path in responses)) {
      unexpectedRequests.push(`${request.method()} ${path}`)
      await route.fulfill({ status: 500, json: { detail: 'Oväntat API-anrop i skrivskyddat browserprov' } }); return
    }
    await route.fulfill({ json: responses[path] })
  })
  await page.route('**/src/workspace/viewports/WorkspaceTabHost.tsx*', route => route.fulfill({
    status: 200, contentType: 'application/javascript',
    body: 'export function WorkspaceTabHost(props) { return "Testvisare " + JSON.stringify({tab: props.tab, restoreLocation: props.restoreLocation, active: props.active}); }',
  }))
  await page.goto('/')
  await expect(page.getByRole('button', { name: 'Byggnadsöversikt', exact: true })).toBeVisible()
  return { unexpectedRequests, pageErrors }
}

test('översikten grupperar, filtrerar och visar aktuell A trots misslyckad B', async ({ page }) => {
  const { unexpectedRequests, pageErrors } = await openFixture(page)
  await page.getByLabel('Meddelande', { exact: true }).fill('Fryst utkast ska finnas kvar efter översikten')
  await page.getByRole('button', { name: 'Byggnadsöversikt', exact: true }).click()
  const overview = page.getByRole('main', { name: 'Byggnadsöversikt' })
  await expect(overview).toBeVisible()
  await expect(page.locator('.workspace-workarea')).toBeHidden()
  await expect(page.locator('.workspace-shell')).toBeVisible()
  await expect(page.locator('#pane-model')).toContainText('"active":false')
  for (const name of ['BIM-filer', 'Ritningar', 'Övriga underlag']) await expect(overview.getByRole('region', { name, exact: true })).toBeVisible()
  const model = overview.getByRole('article', { name: workspace.models[0].title, exact: true })
  await expect(model).toContainText('A')
  await expect(model).toContainText('B')
  await expect(model).toContainText('misslyckades')
  await expect(model.getByRole('button', { name: `Öppna ${workspace.models[0].title} i 3D`, exact: true })).toBeEnabled()
  await expect(overview.getByRole('article', { name: 'OVK-rapport', exact: true })).toContainText('indexering misslyckades')
  await expect(page.getByLabel('Meddelande', { exact: true })).toBeVisible()
  await expect(page.getByLabel('Meddelande', { exact: true })).toHaveValue('Fryst utkast ska finnas kvar efter översikten')
  await page.getByLabel('Meddelande', { exact: true }).fill('Fortsatt utkast från översikten')
  await page.screenshot({ path: '/private/tmp/bim-building-overview-desktop.png', fullPage: true })

  await overview.getByLabel('Våningskoppling i översikt').selectOption('floor-1')
  await expect(overview.getByRole('article', { name: 'Planritning entré', exact: true })).toBeVisible()
  await expect(overview.getByRole('article', { name: 'Fasadritning', exact: true })).toHaveCount(0)
  await expect(overview.getByRole('article', { name: 'OVK-rapport', exact: true })).toHaveCount(0)
  await expect(model).toHaveCount(0)
  await overview.getByLabel('Våningskoppling i översikt').selectOption('__unlinked')
  await expect(overview.getByRole('article', { name: 'OVK-rapport', exact: true })).toBeVisible()
  await expect(model).toBeVisible()
  await expect(overview.getByRole('article', { name: 'Planritning entré', exact: true })).toHaveCount(0)
  await overview.getByLabel('Våningskoppling i översikt').selectOption('')
  await overview.getByLabel('Sök i byggnadens filer').fill('inga-sådana-filer')
  await expect(overview.getByRole('article')).toHaveCount(0)
  await overview.getByRole('button', { name: 'Rensa filter', exact: true }).first().click()
  await expect(overview.getByRole('article')).toHaveCount(4)
  await page.getByRole('button', { name: 'Till arbetsytan', exact: true }).click()
  await expect(page.getByLabel('Meddelande', { exact: true })).toHaveValue('Fortsatt utkast från översikten')
  await expect(page.locator('#pane-model')).toContainText('"active":true')
  expect(unexpectedRequests).toEqual([])
  expect(pageErrors).toEqual([])
})

test('historisk filnamnsträff öppnar exakt revision och modellrad fångar generation', async ({ page }) => {
  const { unexpectedRequests, pageErrors } = await openFixture(page)
  await page.getByRole('button', { name: 'Byggnadsöversikt', exact: true }).click()
  const overview = page.getByRole('main', { name: 'Byggnadsöversikt' })
  await overview.getByLabel('Sök i byggnadens filer').fill('historisk-entre')
  await expect(overview.getByRole('article')).toHaveCount(1)
  await expect(overview).toContainText('Träff i revision A')
  await overview.getByRole('button', { name: 'Öppna Planritning entré revision A', exact: true }).click()
  await expect(overview).not.toBeVisible()
  const activePane = page.getByRole('tabpanel').filter({ visible: true })
  await expect(activePane).toContainText('"versionId":"drawing-a"')
  await expect(activePane).toContainText('"page":1')
  await page.getByRole('button', { name: 'Byggnadsöversikt', exact: true }).click()
  await overview.getByLabel('Sök i byggnadens filer').fill('')
  await overview.getByRole('button', { name: `Öppna ${workspace.models[0].title} i 3D`, exact: true }).click()
  await expect(activePane).toContainText('"modelVersionId":"model-a"')
  await expect(activePane).toContainText('"indexGenerationId":"generation-a"')
  await expect(activePane).not.toContainText('"modelVersionId":"model-b"')
  expect(unexpectedRequests).toEqual([])
  expect(pageErrors).toEqual([])
})

for (const width of [1512, 960, 390, 320]) test(`översikten och chatten ryms på ${width} px utan sidscroll`, async ({ page }) => {
  await page.setViewportSize({ width, height: 844 })
  const { unexpectedRequests, pageErrors } = await openFixture(page)
  await page.getByRole('button', { name: 'Byggnadsöversikt', exact: true }).click()
  const overview = page.getByRole('main', { name: 'Byggnadsöversikt' })
  await expect(overview).toBeVisible()
  await expect(overview.getByRole('article', { name: workspace.models[0].title, exact: true })).toBeVisible()
  for (const name of ['BIM-filer', 'Ritningar', 'Övriga underlag']) await expect(overview.getByRole('region', { name, exact: true })).toBeVisible()
  const input = page.getByLabel('Meddelande', { exact: true })
  await expect(input).toBeInViewport({ ratio: 1 })
  await expect(page.getByRole('button', { name: 'Skicka meddelande', exact: true })).toBeInViewport({ ratio: 1 })
  await input.fill('Fråga från byggnadsöversikten')
  const chat = page.getByRole('complementary', { name: 'Dokumentchatt' })
  expect(await chat.evaluate(element => element.scrollWidth <= element.clientWidth)).toBe(true)
  await page.screenshot({ path: `/private/tmp/bim-building-overview-chat-${width}.png`, fullPage: true })
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true)
  expect(await overview.evaluate(element => element.scrollWidth <= element.clientWidth)).toBe(true)
  await page.getByRole('button', { name: 'Till arbetsytan', exact: true }).click()
  await expect(overview).not.toBeVisible()
  await expect(page.getByLabel('Meddelande', { exact: true })).toBeVisible()
  expect(unexpectedRequests).toEqual([])
  expect(pageErrors).toEqual([])
})

test('uppladdning kräver uttrycklig typ generiskt och behåller vald ritningsvåning', async ({ page }) => {
  const { unexpectedRequests, pageErrors } = await openFixture(page)
  await page.getByRole('button', { name: 'Byggnadsöversikt', exact: true }).click()
  const overview = page.getByRole('main', { name: 'Byggnadsöversikt' })
  await overview.getByRole('button', { name: 'Ladda upp underlag', exact: true }).click()
  const dialog = page.getByRole('dialog')
  await expect(dialog).toBeVisible()
  await expect(dialog.getByLabel('Typ', { exact: true })).toHaveValue('')
  await dialog.getByRole('button', { name: 'Avbryt', exact: true }).click()
  await overview.getByLabel('Våningskoppling i översikt').selectOption('floor-1')
  await overview.getByRole('button', { name: 'Lägg till ritning', exact: true }).click()
  await expect(dialog.getByLabel('Typ', { exact: true })).toHaveValue('drawing')
  await expect(dialog.getByRole('combobox', { name: 'Våningsplan', exact: true })).toHaveValue('floor-1')
  await dialog.getByRole('button', { name: 'Avbryt', exact: true }).click()
  expect(unexpectedRequests).toEqual([])
  expect(pageErrors).toEqual([])
})
