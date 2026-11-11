import { expect, test, type Page, type Route } from '@playwright/test'
import { readFileSync } from 'node:fs'

const ids = { building: 'evidence-building', model: 'evidence-model', version: 'model-v1', generation: 'mesh-g1', object: 'pump-12', issue: 'pump-note', conversation: 'note-chat' }
const oldText = 'UNIK_PUMPNOTERING: lagret ska kontrolleras.'
const model = {
  format: 'mesh-json', units: 'm', axes: 'Y_UP', bounds: [-1, 0, -1, 1, 2, 1], indexGenerationId: ids.generation,
  objects: [{ id: ids.object, name: 'Pump P-12', type: 'IfcBuildingElementProxy',
    positions: [-1, 0, -1, 1, 0, -1, 1, 2, -1, -1, 2, -1, -1, 0, 1, 1, 0, 1, 1, 2, 1, -1, 2, 1],
    indices: [0, 2, 1, 0, 3, 2, 4, 5, 6, 4, 6, 7, 0, 1, 5, 0, 5, 4, 3, 7, 6, 3, 6, 2, 0, 4, 7, 0, 7, 3, 1, 2, 6, 1, 6, 5],
  }],
}
const source = { kind: 'entityRevision', buildingId: ids.building, entityId: ids.issue, entityRevision: 1, entityKind: 'issue', title: 'Pumpens anteckning', excerpt: oldText, index: 1 }

// Complete HTTP fixture: no request can write to the user's running workspace.
async function fixture(page: Page, legacy = false, generationReplay = false, withoutPoint = false, semanticOnly = false) {
  const issue = { id: ids.issue, title: 'Pumpens anteckning', description: oldText, status: 'open', entityRevision: 1,
    location: { kind: 'model', modelVersionId: ids.version, objectId: ids.object, point: [0, 1, 0] }, sources: [], attachments: [] }
  const original = structuredClone(issue)
  const workspace = { building: { id: ids.building, name: 'Isolerat källprov' }, levels: [], issues: [issue], documents: [], jobs: [],
    conversations: [{ id: ids.conversation, title: 'Objektfråga' }, { id: 'note-chat-other', title: 'Annan konversation' }],
    models: [{ id: ids.model, title: 'Teknikmodell', discipline: 'A', currentVersionId: ids.version,
      versions: [{ id: ids.version, modelId: ids.model, revision: 'R1', filename: 'pump.ifc', status: 'ready' }] }],
  }
  const modelSource = { kind: 'model', documentId: ids.model, versionId: ids.version, objectId: semanticOnly ? 'unrendered-pipe' : ids.object, ...(semanticOnly ? { renderable: false } : {}), ...(!withoutPoint ? { point: [0, 1, 0] } : {}), title: 'Teknikmodell', revision: 'R1', excerpt: 'Sparat modellutdrag', ...(generationReplay ? { indexGenerationId: ids.generation } : {}) }
  const messages: unknown[] = legacy || generationReplay ? [{ id: 'legacy-answer', role: 'assistant', content: 'Sparat modellutdrag [1]', status: 'completed', mode: 'sources', citations: [modelSource] }] : []
  if (semanticOnly) workspace.models = [] // Saved semantic evidence does not require a loaded WebGL scene.
  const sent: Record<string, unknown>[] = []; const created: Record<string, unknown>[] = []; const searches: Record<string, unknown>[] = []; const urls: string[] = []; const unexpected: string[] = []; const errors: string[] = []
  page.on('pageerror', error => errors.push(error.message))
  await page.addInitScript(id => localStorage.setItem('bim.buildingId', id), ids.building)
  await page.route('**/auth/session', route => route.fulfill({ json: { authenticated: true, required: false } }))
  await page.route('**/api/v1/**', async route => {
    const url = new URL(route.request().url()); const path = url.pathname.replace('/api/v1', ''); urls.push(path + url.search)
    if (path === '/buildings') return route.fulfill({ json: [workspace.building] })
    if (path === '/capabilities') return route.fulfill({ json: { devEndpoints: false } })
    if (path === `/buildings/${ids.building}/workspace`) return route.fulfill({ json: workspace })
    if (path === `/conversations/${ids.conversation}/messages`) return route.fulfill({ json: messages })
    if (path === '/conversations/note-chat-other/messages') return route.fulfill({ json: [] })
    if (path === `/conversations/${ids.conversation}/messages/stream`) {
      const body = route.request().postDataJSON(); sent.push(body)
      const answer = { id: `answer-${sent.length}`, role: 'assistant', content: 'Anteckningen beskriver kontroll av pumpen. [1]', status: 'completed', mode: 'sources', citations: [source], requestId: body.requestId }
      messages.push({ id: `user-${sent.length}`, role: 'user', content: body.message, status: 'completed', citations: [] }, answer)
      return route.fulfill({ contentType: 'text/event-stream', body: `event: done\ndata: ${JSON.stringify({ messageId: answer.id, requestId: body.requestId, message: answer })}\n\n` })
    }
    if (path === `/buildings/${ids.building}/search`) { searches.push(route.request().postDataJSON()); return route.fulfill({ json: { scope: { versionIds: [ids.version] }, results: [source], coverage: { noteCount: 1 } } }) }
    if (path === `/buildings/${ids.building}/entities/${ids.issue}/revisions/1`) return route.fulfill({ json: { buildingId: ids.building, entityId: ids.issue, entityRevision: 1, entityKind: 'issue', snapshot: original, recordedAt: '2026-10-22T10:00:00Z', operation: 'create' } })
    if (path === `/issues/${ids.issue}` && route.request().method() === 'PATCH') {
      const body = route.request().postDataJSON(); Object.assign(issue, body, { entityRevision: issue.entityRevision + 1 })
      return route.fulfill({ json: issue })
    }
    if (path === `/issues/${ids.issue}`) return route.fulfill({ json: issue })
    if (path === '/issues/created-note' && created.length) return route.fulfill({ json: { ...created.at(-1), id: 'created-note', entityRevision: 1, attachments: [] } })
    if (path === `/buildings/${ids.building}/issues` && route.request().method() === 'POST') { const body = route.request().postDataJSON(); created.push(body); return route.fulfill({ json: { ...body, id: 'created-note', entityRevision: 1, attachments: [] } }) }
    if (/^\/model-versions\/[^/]+\/(manifest|artifact)$/.test(path)) return route.fulfill({ json: generationReplay && !url.searchParams.has('generationId') ? { ...model, indexGenerationId: 'mesh-g2', objects: [{ ...model.objects[0], name: 'Pump ny G2' }] } : model })
    unexpected.push(`${route.request().method()} ${path}`); return route.fulfill({ status: 404, json: { detail: 'Oväntat API-anrop i isolerat källprov' } })
  })
  await page.goto('/')
  if (semanticOnly) await expect(page.locator('.chat-panel .source-card')).toHaveCount(1)
  else await expect(page.locator('.wb-model .wb-viewport-footer')).toContainText('1 modeller · 1 objekt', { timeout: 45_000 })
  return { sent, created, searches, urls, unexpected, errors }
}

async function selectObject(page: Page) {
  if (!await page.locator('.wb-model-objects').isVisible()) await page.getByRole('button', { name: 'Objekt', exact: true }).click()
  await page.locator('.wb-model-objects button').filter({ hasText: 'Pump P-12' }).click()
  await expect(page.getByRole('button', { name: 'Ta bort objekt från sökurval', exact: true })).toBeVisible()
}

test('a persisted sent receipt cannot supersede workspace initialization on reload', async ({ page }) => {
  await fixture(page)
  await page.evaluate(async ({ building, issueId }) => {
    const { putOutbox } = await import('/src/workspace/utils/issueOutbox.ts')
    const draft = { createRequestId: 'receipt-key', title: 'Kvitterat', description: '', status: 'open' as const, location: null, sources: [] }
    await putOutbox({ id: 'receipt-key', buildingId: building, draft, state: 'sent', createdAt: 1, files: [], issue: { ...draft, id: issueId, entityRevision: 1, attachments: [] } })
  }, { building: ids.building, issueId: ids.issue })
  await page.reload()
  await expect(page.locator('.workspace-loading')).toHaveCount(0)
  await expect(page.locator('.wb-viewport-footer')).toContainText('1 modeller · 1 objekt')
  await expect(page.locator('.issue-outbox')).toContainText('Skickat')
})

test('objektval söker anteckning; gammalt svar öppnar samma revision efter redigering och reload', async ({ page }) => {
  const state = await fixture(page)
  await selectObject(page)
  await page.getByLabel('Meddelande', { exact: true }).fill('UNIK_PUMPNOTERING')
  await page.getByRole('button', { name: 'Sök utan AI', exact: true }).click()
  await expect(page.getByRole('region', { name: 'Sökträffar utan AI' })).toContainText(oldText)
  expect(state.searches[0]).toMatchObject({ objectRef: { versionId: ids.version, objectId: ids.object, indexGenerationId: ids.generation }, includeNotes: true, noteScope: 'auto', versionIds: [ids.version] })
  { const removeImage = page.getByRole('button', { name: 'Ta bort bilden från frågan', exact: true }); if (await removeImage.isVisible()) await removeImage.click() }
  await page.getByRole('button', { name: 'Skicka meddelande', exact: true }).click()
  await expect(page.locator('.chat-panel .source-card')).toHaveCount(1)
  expect(state.sent[0]).toMatchObject({ objectRef: { versionId: ids.version, objectId: ids.object, indexGenerationId: ids.generation }, includeNotes: true })
  await openChatSources(page)
  await page.locator('.chat-panel .source-card').click()
  let snapshot = page.getByLabel('Sparad källrevision', { exact: true })
  await expect(snapshot).toContainText(oldText)
  await page.screenshot({ path: '/private/tmp/bim-b1-evidence-desktop.png', fullPage: true })
  await page.setViewportSize({ width: 390, height: 844 })
  await expect(snapshot).toBeVisible()
  await page.screenshot({ path: '/private/tmp/bim-b1-evidence-mobile.png', fullPage: true })
  await page.setViewportSize({ width: 1512, height: 982 })
  await snapshot.getByRole('button', { name: 'Visa aktuell anteckning om den finns', exact: true }).click()
  await page.getByRole('button', { name: 'Redigera', exact: true }).click()
  await page.getByRole('textbox', { name: 'Beskrivning', exact: true }).fill('NY TEXT: pumpen har åtgärdats.')
  await page.getByRole('button', { name: 'Spara problem', exact: true }).click()
  await expect(page.getByRole('complementary', { name: 'Valt problem', exact: true })).toContainText('NY TEXT')
  await openChatSources(page)
  await page.locator('.chat-panel .source-card').click()
  snapshot = page.getByLabel('Sparad källrevision', { exact: true })
  await expect(snapshot).toContainText(oldText); await expect(snapshot).not.toContainText('NY TEXT')
  await page.reload()
  await openChatSources(page)
  await page.locator('.chat-panel .source-card').click()
  await expect(page.getByLabel('Sparad källrevision', { exact: true })).toContainText(oldText)
  expect(state.unexpected).toEqual([]); expect(state.errors).toEqual([])
})

test('objektutkast förblir fryst efter nytt val och kan tas bort uttryckligen', async ({ page }) => {
  const state = await fixture(page)
  await selectObject(page)
  await page.getByLabel('Meddelande', { exact: true }).fill('Kontrollera objektet')
  await page.getByTitle('Visa hela modellen', { exact: true }).click()
  await expect(page.getByRole('button', { name: 'Ta bort objekt från sökurval', exact: true })).toBeVisible()
  { const removeImage = page.getByRole('button', { name: 'Ta bort bilden från frågan', exact: true }); if (await removeImage.isVisible()) await removeImage.click() }
  await page.getByRole('button', { name: 'Skicka meddelande', exact: true }).click()
  await expect.poll(() => state.sent.length).toBe(1)
  expect(state.sent[0].objectRef).toMatchObject({ versionId: ids.version, objectId: ids.object })
  await selectObject(page)
  await page.getByRole('button', { name: 'Ta bort objekt från sökurval', exact: true }).click()
  await page.getByLabel('Meddelande', { exact: true }).fill('Endast modell')
  { const removeImage = page.getByRole('button', { name: 'Ta bort bilden från frågan', exact: true }); if (await removeImage.isVisible()) await removeImage.click() }
  await page.getByRole('button', { name: 'Skicka meddelande', exact: true }).click()
  await expect.poll(() => state.sent.length).toBe(2)
  expect(state.sent[1]).not.toHaveProperty('objectRef'); expect(state.sent[1].includeNotes).toBe(true)
  let pendingSearch: Route | undefined
  await page.route(`**/api/v1/buildings/${ids.building}/search`, route => { pendingSearch = route })
  await page.getByLabel('Meddelande', { exact: true }).fill('Sök före konversationsbyte')
  await page.getByRole('button', { name: 'Sök utan AI', exact: true }).click()
  await expect.poll(() => Boolean(pendingSearch)).toBe(true)
  await page.getByRole('combobox', { name: 'Konversation', exact: true }).selectOption('note-chat-other')
  await pendingSearch!.fulfill({ json: { scope: { versionIds: [ids.version] }, results: [source], coverage: { noteCount: 1 } } })
  await expect(page.getByRole('region', { name: 'Sökträffar utan AI' })).toHaveCount(0)
  await expect(page.getByRole('button', { name: 'Sök utan AI', exact: true })).toBeEnabled()
  expect(state.unexpected).toEqual([]); expect(state.errors).toEqual([])
})

test('modellkälla utan generation visar sparat utdrag och original utan att byta geometri', async ({ page }) => {
  const state = await fixture(page, true)
  const before = state.urls.filter(url => /\/(manifest|artifact)/.test(url)).length
  await openChatSources(page)
  await page.locator('.chat-panel .source-card').click()
  const snapshot = page.getByLabel('Sparad källrevision', { exact: true })
  await expect(snapshot).toContainText('Konverteringsgeneration okänd')
  await expect(snapshot).toContainText('Sparat modellutdrag')
  await expect(snapshot.getByRole('link', { name: 'Öppna exakt IFC-original', exact: true })).toHaveAttribute('href', `/api/v1/model-versions/${ids.version}/file`)
  expect(state.urls.filter(url => /\/(manifest|artifact)/.test(url))).toHaveLength(before)
  expect(state.unexpected).toEqual([]); expect(state.errors).toEqual([])
})

test('generationsbunden GUID-källa utan punkt fokuserar geometri utan att skapa problemplats', async ({ page }) => {
  const state = await fixture(page, false, true, true)
  await openChatSources(page)
  await page.locator('.chat-panel .source-card').click()
  await expect(page.locator('.wb-model-selection')).toContainText('Pump P-12')
  await expect(page.getByLabel('Sparad källrevision', { exact: true })).toHaveCount(0)
  expect(state.urls).toContain(`/model-versions/${ids.version}/artifact?generationId=${ids.generation}`)
  await page.getByRole('button', { name: 'Nytt problem', exact: true }).click()
  const editor = page.getByRole('complementary', { name: 'Nytt problem', exact: true })
  await expect(editor.locator('.location-capture')).not.toHaveClass(/has-location/)
  await expect(editor.locator('.pending-file')).toHaveCount(0)
  expect(state.unexpected).toEqual([]); expect(state.errors).toEqual([])
})

test('IFC-objekt utan visningsgeometri öppnar sparat utdrag och exakt original', async ({ page }) => {
  const state = await fixture(page, false, true, true, true)
  const before = state.urls.filter(url => /\/(manifest|artifact)/.test(url)).length
  await openChatSources(page)
  await page.locator('.chat-panel .source-card').click()
  const snapshot = page.getByRole('dialog')
  await expect(snapshot).toContainText('saknar konverterad visningsgeometri')
  await expect(snapshot).toContainText('Sparat modellutdrag')
  await expect(snapshot.getByRole('link', { name: 'Öppna exakt IFC-original' })).toHaveAttribute('href', `/api/v1/model-versions/${ids.version}/file`)
  expect(state.urls.filter(url => /\/(manifest|artifact)/.test(url))).toHaveLength(before)
  expect(state.unexpected).toEqual([]); expect(state.errors).toEqual([])
})

test('samma IFC-version återöppnar G1 efter G2 och ny geometrisk plats behåller G1', async ({ page }) => {
  const state = await fixture(page, false, true)
  await page.getByRole('button', { name: 'Objekt', exact: true }).click()
  await expect(page.locator('.wb-model-objects')).toContainText('Pump ny G2')
  await openChatSources(page)
  await page.locator('.chat-panel .source-card').click()
  await expect(page.locator('.wb-model-selection')).toContainText('Pump P-12')
  expect(state.urls.some(value => { const url = new URL(value, 'http://fixture'); return url.pathname === `/model-versions/${ids.version}/manifest` && url.searchParams.get('generationId') === ids.generation })).toBe(true)
  expect(state.urls).toContain(`/model-versions/${ids.version}/artifact?generationId=${ids.generation}`)
  const canvas = page.locator('.wb-model-canvas'); const bounds = (await canvas.boundingBox())!
  await canvas.click({ position: { x: bounds.width / 2 + 30, y: bounds.height / 2 + 20 } })
  await page.getByRole('button', { name: 'Nytt problem', exact: true }).click()
  const editor = page.getByRole('complementary', { name: 'Nytt problem', exact: true })
  await expect(editor.locator('.location-capture')).toHaveClass(/has-location/)
  await editor.getByRole('textbox', { name: 'Rubrik', exact: true }).fill('Kontroll på historisk geometri')
  for (const remove of await editor.locator('.pending-file button').all()) await remove.click()
  await editor.getByRole('button', { name: 'Spara problem', exact: true }).click()
  await expect.poll(() => state.created.length).toBe(1)
  expect(state.created[0].location).toMatchObject({ modelVersionId: ids.version, indexGenerationId: ids.generation, objectId: ids.object }); expect(state.created[0].sources).toEqual([expect.objectContaining({ kind: 'model', versionId: ids.version, indexGenerationId: ids.generation, objectId: ids.object })])
  expect(state.unexpected).toEqual([]); expect(state.errors).toEqual([])
})

test('arkiverade modell- och PDF-källor öppnas utan att återinföras i aktivt sökurval', async ({ page }) => {
  const state = await fixture(page)
  await page.route(`**/api/v1/conversations/${ids.conversation}/messages`, route => route.fulfill({ json: [{ id: 'archived-answer', role: 'assistant', content: 'Sparade källor [1] [2]', status: 'completed', mode: 'sources', citations: [
    { kind: 'model', documentId: 'archive-model', versionId: 'archive-model-v1', indexGenerationId: ids.generation, objectId: ids.object, point: [0, 1, 0], title: 'Arkiverad modell', revision: 'A' },
    { documentId: 'archive-document', versionId: 'archive-pdf-v1', page: 1, title: 'Arkiverad ritning', filename: 'archive.pdf', revision: 'A' },
  ] }] }))
  const pdf = readFileSync(new URL('./fixtures/plan-A.pdf', import.meta.url))
  await page.route('**/api/v1/document-versions/archive-pdf-v1/**', route => {
    const path = new URL(route.request().url()).pathname
    if (path.endsWith('/file')) return route.fulfill({ contentType: 'application/pdf', body: pdf })
    if (path.endsWith('/pages')) return route.fulfill({ json: [{ page: 1, width: 600, height: 800, rotation: 0, userUnit: 1, pdfToPage: [1, 0, 0, -1, 0, 800] }] })
    return route.fulfill({ json: path.endsWith('/calibration') ? null : [] })
  })
  await page.reload()
  await openChatSources(page)
  await page.locator('.chat-panel .source-card').filter({ hasText: 'Arkiverad modell' }).click()
  await expect(page.locator('.wb-model-selection')).toContainText('Pump P-12')
  await expect(page.getByRole('status')).toContainText('Sparad modellkälla · skrivskyddad')
  await expect(page.getByRole('button', { name: 'Nytt problem', exact: true })).toBeDisabled()
  await expect(page.locator('.chat-context-sources .context-chip')).toHaveCount(0)
  await openChatSources(page)
  await page.locator('.chat-panel .source-card').filter({ hasText: 'Arkiverad ritning' }).click()
  await expect(page.locator('.wb-pdf:visible canvas')).toBeVisible()
  await expect(page.locator('.chat-context-sources .context-chip')).toHaveCount(0)
  await page.getByLabel('Meddelande', { exact: true }).fill('Arkiverad källa är inget nytt scope')
  await expect(page.getByRole('button', { name: 'Skicka meddelande', exact: true })).toBeDisabled()
  expect(state.unexpected).toEqual([]); expect(state.errors).toEqual([])
})

async function openChatSources(page: Page) {
  await expect(page.locator('.chat-message.assistant details.message-sources > summary').first()).toBeVisible()
  for (const summary of await page.locator('.chat-message.assistant details.message-sources:not([open]) > summary').all()) await summary.click()
}
