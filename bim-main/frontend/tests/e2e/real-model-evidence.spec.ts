import { expect, test, type Page } from '@playwright/test'
import { readFileSync } from 'node:fs'

// Opt-in, read-only browser check against the actual imported public model.
// Never seed demo data or send chat/API mutations to this profile.
test('verklig DigitalHub-källa utan punkt öppnar rätt GUID utan nytt problemankare', async ({ page, request }) => {
  test.skip(process.env.WORKSPACE_REAL_E2E !== '1', 'Requires the local real-data profile and D076 verification dialogue')
  test.setTimeout(120_000)
  const imported = JSON.parse(readFileSync(new URL('../../../../bim-data/reports/workspace-import.json', import.meta.url), 'utf8'))
  const row = imported.files.find((item: { source_id: string; relative_path: string }) => item.source_id === 'digital_hub' && item.relative_path.endsWith('/arc.ifc'))
  const workspace = await (await request.get(`/api/v1/buildings/${row.building_id}/workspace`)).json()
  const conversation = workspace.conversations.find((item: { title: string }) => item.title === 'Verifiering D076 — dh-doors')
  expect(conversation).toBeTruthy()
  const messages = await (await request.get(`/api/v1/conversations/${conversation.id}/messages`)).json()
  const source = messages.flatMap((message: { citations: unknown[] }) => message.citations).find((item: { kind: string; objectId?: string; point?: number[]; indexGenerationId?: string }) => item.kind === 'model' && item.objectId && !item.point && item.indexGenerationId)
  expect(source).toBeTruthy()
  const writes: string[] = []; const errors: string[] = []; const urls: string[] = []
  page.on('pageerror', error => errors.push(error.message))
  await page.route('**/api/v1/**', route => {
    urls.push(route.request().url())
    if (route.request().method() !== 'GET') { writes.push(route.request().method() + ' ' + route.request().url()); return route.abort() }
    return route.continue()
  })
  await page.addInitScript(id => { localStorage.setItem('bim.buildingId', id); localStorage.setItem('bim.libraryOpen', 'false') }, row.building_id)
  await page.goto('/')
  await expect(page.locator('.wb-model .wb-viewport-footer')).toContainText('1013', { timeout: 90_000 })
  await page.getByRole('combobox', { name: 'Konversation', exact: true }).selectOption(conversation.id)
  await openChatSources(page)
  await page.locator('.chat-panel .source-card').filter({ hasText: source.objectId }).click()
  await expect(page.locator('.wb-model-selection')).toContainText(source.objectId)
  await expect(page.getByLabel('Sparad källrevision', { exact: true })).toHaveCount(0)
  expect(urls.some(url => url.includes(`/model-versions/${source.versionId}/manifest?generationId=${source.indexGenerationId}`))).toBeTruthy()
  await page.getByRole('button', { name: 'Nytt problem', exact: true }).click()
  const editor = page.getByRole('complementary', { name: 'Nytt problem', exact: true })
  await expect(editor.locator('.location-capture')).not.toHaveClass(/has-location/)
  await expect(editor.locator('.pending-file')).toHaveCount(0)
  expect(writes).toEqual([]); expect(errors).toEqual([])
  await page.screenshot({ path: '/private/tmp/bim-d076-real-object-source.png' })
})

async function openChatSources(page: Page) {
  await expect(page.locator('.chat-message.assistant details.message-sources > summary').first()).toBeVisible()
  for (const summary of await page.locator('.chat-message.assistant details.message-sources:not([open]) > summary').all()) await summary.click()
}
