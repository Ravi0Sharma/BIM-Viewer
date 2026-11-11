import { expect, test, type Page } from '@playwright/test'

async function harness(page: Page) {
  await page.route('**/outbox-harness', route => route.fulfill({ contentType: 'text/html', body: '<html><body><div id="root"></div><script type="module">import {render} from "/tests/e2e/outboxHarness.tsx"; render()</script></body></html>' }))
  await page.goto('/outbox-harness')
}
async function register(page: Page, title: string) {
  await page.getByRole('button', { name: 'Registrera', exact: true }).click()
  await page.getByRole('textbox', { name: 'Rubrik', exact: true }).fill(title)
  await page.getByRole('button', { name: 'Spara problem', exact: true }).click()
  await expect(page.getByRole('complementary', { name: 'Nytt problem', exact: true })).toHaveCount(0)
}
test('native IndexedDB survives reload and lost create/upload acknowledgements without duplicates', async ({ page }) => {
  const creates: unknown[] = [], uploads: string[] = []
  let loseCreate = true, loseUpload = true
  let issue: Record<string, unknown> | undefined
  await page.route('**/api/v1/**', async route => {
    const path = new URL(route.request().url()).pathname
    if (path.endsWith('/buildings/test-building/issues')) {
      const body = route.request().postDataJSON(); creates.push(body)
      issue ??= { ...body, id: 'issue-1', entityRevision: 1, attachments: [] }
      if (loseCreate) return route.abort('failed')
      return route.fulfill({ json: issue })
    }
    if (path.endsWith('/issues/issue-1/attachments')) {
      uploads.push(route.request().postDataBuffer()!.toString())
      issue!.attachments = [{ id: 'attachment-1', kind: 'file', filename: 'photo.jpg' }]; issue!.entityRevision = 2
      if (loseUpload) return route.abort('failed')
      return route.fulfill({ json: (issue!.attachments as unknown[])[0] })
    }
    if (path.endsWith('/issues/issue-1')) return route.fulfill({ json: issue })
    return route.fulfill({ status: 404, json: { detail: 'Unexpected request' } })
  })
  await harness(page)
  await register(page, 'Fryst problem')
  await expect(page.locator('.issue-outbox')).toContainText('Väntar')
  loseCreate = false
  await page.reload()
  await expect.poll(() => uploads.length).toBeGreaterThan(0)
  await expect(page.locator('.issue-outbox')).toContainText('Väntar')
  loseUpload = false
  await page.reload()
  await expect(page.locator('.issue-outbox')).toContainText('Skickat')
  expect(creates.length).toBeGreaterThanOrEqual(2)
  for (const body of creates) expect(body).toEqual(creates[0])
  expect(creates[0]).toMatchObject({ location: { versionId: 'revision-A', page: 2, point: [12, 34] } })
  const keys = uploads.map(body => /name="requestId"\r\n\r\n([^\r]+)/.exec(body)?.[1])
  expect(keys.every(key => key && key === keys[0])).toBe(true)
  expect(uploads.every(body => body.includes('frozen-photo') && body.includes('photo.jpg'))).toBe(true)
  expect(issue!.attachments).toHaveLength(1)
})

test('a permanent record failure allows the next item through; local storage failure keeps the editor', async ({ page }) => {
  let issue: Record<string, unknown>
  await page.route('**/api/v1/**', async route => {
    const path = new URL(route.request().url()).pathname
    if (path.endsWith('/issues') && route.request().method() === 'POST') {
      const body = route.request().postDataJSON()
      if (body.title === 'Felaktig post') return route.fulfill({ status: 422, json: { detail: 'Platsen behöver ändras' } })
      issue = { ...body, id: 'good', entityRevision: 1, attachments: [] }; return route.fulfill({ json: issue })
    }
    if (path.endsWith('/attachments')) return route.fulfill({ json: { id: 'photo' } })
    if (path.endsWith('/issues/good')) return route.fulfill({ json: issue })
    return route.fulfill({ status: 404, json: {} })
  })
  await harness(page)
  await register(page, 'Felaktig post')
  await expect(page.locator('.issue-outbox li').filter({ hasText: 'Felaktig post' })).toContainText('Behöver åtgärdas')
  await register(page, 'Fungerande post')
  await expect(page.locator('.issue-outbox li').filter({ hasText: 'Fungerande post' })).toContainText('Skickat')
  await page.getByRole('button', { name: 'Öppna för åtgärd', exact: true }).click()
  await expect(page.getByRole('textbox', { name: 'Rubrik', exact: true })).toHaveValue('Felaktig post')
  await expect(page.locator('.pending-file')).toContainText('photo.jpg')
  await page.getByRole('textbox', { name: 'Rubrik', exact: true }).fill('Rättad post')
  await page.getByRole('button', { name: 'Spara problem', exact: true }).click()
  await expect(page.locator('.issue-outbox li').filter({ hasText: 'Rättad post' })).toContainText('Skickat')
  await expect(page.locator('.issue-outbox li').filter({ hasText: 'Felaktig post' })).toHaveCount(0)
  await page.evaluate(() => { IDBObjectStore.prototype.add = () => { throw new DOMException('Quota exceeded', 'QuotaExceededError') } })
  await page.getByRole('button', { name: 'Registrera', exact: true }).click()
  await page.getByRole('textbox', { name: 'Rubrik', exact: true }).fill('Får inte försvinna')
  await page.getByRole('button', { name: 'Spara problem', exact: true }).click()
  await expect(page.getByRole('textbox', { name: 'Rubrik', exact: true })).toHaveValue('Får inte försvinna')
  await expect(page.getByRole('alert')).toContainText('Quota exceeded')
})
