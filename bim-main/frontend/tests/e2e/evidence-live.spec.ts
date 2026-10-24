import { expect, test, type Page } from '@playwright/test'

// Real API and WebGL, isolated synthetic data. The fixture's bounds centre is
// only a synthetic note anchor; this test makes no claim about a surface pick.
test('live object search keeps a cited note revision after edit, delete and reload', async ({ page, request }) => {
  test.setTimeout(120_000)
  const errors: string[] = []
  page.on('pageerror', error => errors.push(error.message))
  const token = `evidencelive${Date.now()}`
  const title = `Syntetisk anteckning ${token}`
  const originalText = `${token}: Ursprunglig syntetisk kontroll av objektets dokumentation.`
  const changedText = `${token}: Senare text som inte får ersätta den citerade revisionen.`
  const created = await request.post('/api/v1/buildings', { data: { name: `Syntetiskt B0/B1 liveprov ${token}` } })
  expect(created.ok(), await created.text()).toBeTruthy()
  const building = await created.json()
  const seeded = await request.post(`/api/v1/buildings/${building.id}/demo-seed`, { data: {} })
  expect(seeded.ok(), await seeded.text()).toBeTruthy()
  const workspace = await (await request.get(`/api/v1/buildings/${building.id}/workspace`)).json()
  const model = workspace.models[0]
  const version = model.versions.find((item: { id: string }) => item.id === model.currentVersionId)
  expect(version.indexGenerationId).toBeTruthy()
  const manifestResponse = await request.get(`/api/v1/model-versions/${version.id}/manifest?generationId=${version.indexGenerationId}`)
  expect(manifestResponse.ok(), await manifestResponse.text()).toBeTruthy()
  const manifest = await manifestResponse.json()
  expect(manifest.indexGenerationId).toBe(version.indexGenerationId)
  expect(manifest.isDemo || manifest.demo).toBeTruthy()
  const object = manifest.objects.find((item: { id: string }) => item.id === 'demo-wall-1')
  expect(object).toBeTruthy()
  const point = [0, 1, 2].map(axis => (manifest.bounds[axis] + manifest.bounds[axis + 3]) / 2)
  const noteResponse = await request.post(`/api/v1/buildings/${building.id}/issues`, { data: {
    title, description: originalText, status: 'open', sources: [], createRequestId: token,
    location: { kind: 'model', modelVersionId: version.id, objectId: object.id, point, visibleModelVersionIds: [version.id] },
  } })
  expect(noteResponse.ok(), await noteResponse.text()).toBeTruthy()
  const note = await noteResponse.json()
  await page.addInitScript(id => {
    localStorage.setItem('bim.buildingId', id)
    localStorage.setItem('bim.libraryOpen', 'false')
  }, building.id)
  await page.goto('/')
  await expect(page.locator('.wb-model .wb-viewport-footer')).toContainText('10 objekt', { timeout: 45_000 })
  await page.getByRole('button', { name: 'Objekt', exact: true }).click()
  await page.locator('.wb-model-objects button').filter({ hasText: object.name }).first().click()
  await expect(page.locator('.wb-model-selection code')).toHaveText(object.id)
  await expect(page.getByRole('button', { name: 'Ta bort objekt från sökurval' })).toBeVisible()
  await page.getByRole('textbox', { name: 'Meddelande' }).fill(token)

  const searchResponse = page.waitForResponse(response => response.url().endsWith(`/buildings/${building.id}/search`) && response.request().method() === 'POST')
  await page.getByRole('button', { name: 'Sök utan AI', exact: true }).click()
  const search = await (await searchResponse).json()
  expect(search.results.some((source: { kind?: string; entityId?: string; entityRevision?: number }) =>
    source.kind === 'entityRevision' && source.entityId === note.id && source.entityRevision === 1)).toBeTruthy()
  const searchSource = page.getByLabel('Sökträffar utan AI').locator('.source-card').filter({ hasText: title })
  await expect(searchSource).toBeVisible()
  await searchSource.click()
  const dialog = page.getByRole('dialog')
  await expect(dialog).toContainText('Sparad anteckning · revision 1')
  await expect(dialog).toContainText('Skrivskyddad')
  await expect(dialog).toContainText(originalText)
  await page.getByRole('button', { name: 'Stäng dialog' }).click()

  const sent = page.waitForRequest(req => req.url().endsWith('/messages/stream') && req.method() === 'POST')
  await page.getByRole('button', { name: 'Skicka meddelande', exact: true }).click()
  expect((await sent).postDataJSON().objectRef).toEqual({ versionId: version.id, objectId: object.id, indexGenerationId: version.indexGenerationId })
  await openChatSources(page)
  const savedSource = page.locator('.chat-message.assistant .source-card').filter({ hasText: title })
  await expect(savedSource).toContainText('sparad revision 1')
  await expect(page.locator('.chat-message.assistant .message-content')).toContainText(originalText)
  await expect(page.getByRole('button', { name: 'Stoppa svar' })).toHaveCount(0)

  const patch = await request.patch(`/api/v1/issues/${note.id}`, { data: { entityRevision: 1, description: changedText, status: 'resolved' } })
  expect(patch.ok(), await patch.text()).toBeTruthy()
  const updated = await patch.json()
  const deleted = await request.delete(`/api/v1/issues/${note.id}?entityRevision=${updated.entityRevision}`)
  expect(deleted.ok(), await deleted.text()).toBeTruthy()
  expect((await request.get(`/api/v1/issues/${note.id}`)).status()).toBe(404)
  const currentSearch = await request.post(`/api/v1/buildings/${building.id}/search`, { data: {
    question: token, versionIds: [version.id], includeNotes: true, noteScope: 'linked',
    objectRef: { versionId: version.id, objectId: object.id, indexGenerationId: version.indexGenerationId },
  } })
  expect(currentSearch.ok(), await currentSearch.text()).toBeTruthy()
  expect((await currentSearch.json()).results.some((source: { entityId?: string }) => source.entityId === note.id)).toBeFalsy()

  await page.reload()
  await openChatSources(page)
  await expect(savedSource).toContainText('sparad revision 1')
  await savedSource.click()
  await expect(dialog).toContainText('Sparad anteckning · revision 1')
  await expect(dialog).toContainText(originalText)
  await expect(dialog).not.toContainText(changedText)
  await expect(dialog).toContainText('Status i denna revision: Öppet')
  await page.screenshot({ path: '/private/tmp/bim-b1-live-api.png', fullPage: true })
  expect(errors).toEqual([])
})

async function openChatSources(page: Page) {
  await expect(page.locator('.chat-message.assistant details.message-sources > summary').first()).toBeVisible()
  for (const details of await page.locator('.chat-message.assistant details.message-sources').all()) {
    if (await details.getAttribute('open') === null) await details.locator('summary').click()
  }
}
