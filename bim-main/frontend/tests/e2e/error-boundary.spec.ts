import { expect, test } from '@playwright/test'

// Editing workflows explicitly open the optional library.
test.beforeEach(async ({ page }) => { await page.addInitScript(() => localStorage.setItem('bim.libraryOpen', 'true')) })

test('ett visarfel och lokal återstart bevarar chatt, bibliotek och problemutkast', async ({ page, request }) => {
  const building = await (await request.post('/api/v1/buildings', { data: { name: `Visarfel ${Date.now()}` } })).json()
  await request.post(`/api/v1/buildings/${building.id}/demo-seed`)
  await page.addInitScript(id => localStorage.setItem('bim.buildingId', id), building.id)
  // Fault only the viewer module; the real workspace and its draft handling run unchanged.
  await page.route('**/src/workspace/viewports/WorkspaceTabHost.tsx*', route => route.fulfill({
    status: 200, contentType: 'application/javascript',
    body: 'export function WorkspaceTabHost() { if (!window.__viewerRecovered) throw new Error("Avsiktligt renderfel i test"); return "Visaren återställd"; }',
  }))
  await page.goto('/')
  await expect(page.getByText('Vyn kunde inte öppnas.', { exact: true })).toBeVisible()
  await expect(page.getByRole('complementary', { name: 'Dokumentchatt' })).toBeVisible()
  await expect(page.getByRole('complementary', { name: 'Project content' })).toBeVisible()
  await page.getByRole('button', { name: 'Nytt problem', exact: true }).click()
  await page.getByLabel('Rubrik', { exact: true }).fill('Utkastet ska ligga kvar')
  await page.getByLabel('Meddelande', { exact: true }).fill('Texten i chatten ligger också kvar')
  await page.evaluate(() => { (window as Window & { __viewerRecovered?: boolean }).__viewerRecovered = true })
  await page.getByRole('button', { name: 'Försök öppna vyn igen', exact: true }).click()
  await expect(page.getByText('Visaren återställd', { exact: true })).toBeVisible()
  await expect(page.getByLabel('Rubrik', { exact: true })).toHaveValue('Utkastet ska ligga kvar')
  await expect(page.getByLabel('Meddelande', { exact: true })).toHaveValue('Texten i chatten ligger också kvar')
  await expect(page.getByText('Osparade ändringar', { exact: true }).first()).toBeVisible()
})
