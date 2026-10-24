import { expect, test, type Page } from '@playwright/test'
import { readFileSync } from 'node:fs'

// Run only against an isolated workspace with dev endpoints enabled.
test('saved issues reach chat across file scopes and preserve clickable revisions', async ({ page, request }) => {
  test.setTimeout(120_000)
  const errors: string[] = []
  page.on('pageerror', error => errors.push(error.message))
  const building = await (await request.post('/api/v1/buildings', { data: { name: `D071 syntetiskt ${Date.now()}` } })).json()
  const pdf = readFileSync(new URL('./fixtures/plan-A.pdf', import.meta.url))
  async function document(title: string) {
    const uploaded = await request.post(`/api/v1/buildings/${building.id}/documents`, {
      multipart: { file: { name: `${title}.pdf`, mimeType: 'application/pdf', buffer: pdf }, title, kind: 'drawing', revision: 'A' },
    })
    expect(uploaded.ok(), await uploaded.text()).toBeTruthy()
    const result = await uploaded.json()
    await expect.poll(async () => (await (await request.get(`/api/v1/buildings/${building.id}/workspace`)).json()).documents.find((d: { id: string }) => d.id === result.document.id)?.versions[0]?.indexStatus, { timeout: 45_000 }).toBe('ready')
    return result.versionId as string
  }
  const architecture = await document('Arkitektur')
  const ventilation = await document('Ventilation')
  async function issue(title: string, versionId: string) {
    const response = await request.post(`/api/v1/buildings/${building.id}/issues`, { data: {
      title, description: 'Syntetisk kontrollanteckning', status: 'open', sources: [], createRequestId: title,
      location: { kind: 'drawing', versionId, page: 1, point: [20, 30] },
    } })
    expect(response.ok(), await response.text()).toBeTruthy()
    return response.json()
  }
  const original = await issue('test', architecture)
  await issue('spricka', ventilation)
  await page.addInitScript(id => { localStorage.setItem('bim.buildingId', id); localStorage.setItem('bim.libraryOpen', 'true') }, building.id)
  await page.goto('/')
  async function open(title: string) {
    await page.locator('.document-open').filter({ hasText: title }).click()
    await expect(page.locator('.wb-pdf:visible canvas')).toBeVisible()
  }
  async function ask(question: string) {
    await page.getByLabel('Meddelande', { exact: true }).fill(question)
    await page.getByRole('button', { name: 'Skicka meddelande', exact: true }).click()
    await expect(page.getByRole('button', { name: 'Stoppa svar', exact: true })).toHaveCount(0)
    return page.locator('.chat-message.assistant').last()
  }
  await open('Arkitektur')
  await page.getByLabel('Meddelande', { exact: true }).fill('Vilka rapporterade problem finns i den här ritningen?')
  await page.getByRole('button', { name: 'Sök utan AI', exact: true }).click()
  await expect(page.getByLabel('Sökträffar utan AI')).toContainText('Rapporterade problem i urvalet: 1. Visar 1.')
  const first = await ask(await page.getByLabel('Meddelande', { exact: true }).inputValue())
  await expect(first).toContainText('valda underlag: 1')
  await expect(first).toContainText('test')
  await expect(first).not.toContainText('spricka')
  await first.locator('.inline-citation').click()
  await expect(page.getByRole('dialog')).toContainText('Sparad anteckning · revision 1')
  await page.getByRole('button', { name: 'Stäng dialog' }).click()
  const both = await ask('jag rapporterad ett problem ser du det')
  await expect(both).toContainText('byggnaden: 2')
  await expect(both).toContainText('test')
  await expect(both).toContainText('spricka')
  expect((await request.patch(`/api/v1/issues/${original.id}`, { data: { entityRevision: 1, title: 'ändrad' } })).ok()).toBeTruthy()
  expect((await request.delete(`/api/v1/issues/${original.id}?entityRevision=2`)).ok()).toBeTruthy()
  await page.reload()
  await openChatSources(page)
  await page.locator('.chat-message.assistant .source-card').filter({ hasText: /^test/ }).first().click()
  await expect(page.getByRole('dialog')).toContainText('Sparad anteckning · revision 1')
  await expect(page.getByRole('dialog')).toContainText('test')
  await expect(page.getByRole('dialog')).not.toContainText('ändrad')
  await page.getByRole('button', { name: 'Stäng dialog' }).click()
  await open('Ventilation')
  const vent = await ask('vilka raporterad problem ser du i denna ritning?')
  await expect(vent).toContainText('valda underlag: 1')
  await expect(vent).toContainText('spricka')
  await open('Arkitektur')
  const empty = await ask('Vilka rapporterade problem finns i denna ritning?')
  await expect(empty).toContainText('Inga rapporterade problem hittades i urvalet')
  await expect(empty.locator('.inline-citation')).toHaveCount(0)
  await page.setViewportSize({ width: 390, height: 844 })
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy()
  await page.screenshot({ path: '/private/tmp/bim-d071-issue-chat-mobile.png', fullPage: true })
  expect(errors).toEqual([])
})

async function openChatSources(page: Page) {
  await expect(page.locator('.chat-message.assistant details.message-sources > summary').first()).toBeVisible()
  for (const details of await page.locator('.chat-message.assistant details.message-sources').all()) {
    if (await details.getAttribute('open') === null) await details.locator('summary').click()
  }
}
