import { expect, test, type Page } from '@playwright/test'
import { readFileSync } from 'node:fs'
import { createHash } from 'node:crypto'

const ids = { building: 'scope-building', conversation: 'scope-conversation', drawing: 'scope-drawing', a: 'drawing-a', b: 'drawing-b', report: 'report-current', model: 'model-a', oldModel: 'model-a-old', currentModel: 'model-a-current', unloadedModel: 'model-v-current' }
const currentProject = [ids.b, ids.report, ids.currentModel, ids.unloadedModel].sort()
const pdf = readFileSync(new URL('./fixtures/plan-A.pdf', import.meta.url))

function modelArtifact(versionId: string) {
  const historical = versionId === ids.oldModel
  return {
    indexGenerationId: historical ? 'historical-generation' : `generation-${versionId}`, format: 'mesh-json', units: 'm', axes: 'Y_UP', bounds: [-1, 0, -1, 1, 2, 1],
    levels: [{ id: 'ground', name: 'Entréplan', elevation: 0 }],
    objects: [{ id: historical ? 'old-wall' : 'current-wall', name: historical ? 'Historisk vägg' : 'Aktuell vägg', type: 'IfcWall', levelId: 'ground',
      positions: [-1, 0, -1, 1, 0, -1, 1, 2, -1, -1, 2, -1, -1, 0, 1, 1, 0, 1, 1, 2, 1, -1, 2, 1],
      indices: [0, 2, 1, 0, 3, 2, 4, 5, 6, 4, 6, 7, 0, 1, 5, 0, 5, 4, 3, 7, 6, 3, 6, 2, 0, 4, 7, 0, 7, 3, 1, 2, 6, 1, 6, 5],
    }],
  }
}

// Every API request is intercepted. These tests never create or change live project data.
async function workspaceFixture(page: Page, options: { modelOnly?: boolean; modelCitation?: boolean; invalidCitation?: boolean; savedMessages?: Record<string, unknown>[]; withoutModel?: boolean; otherConversation?: boolean; visual?: boolean; visualFailure?: boolean } = {}) {
  const sent: { versionIds: string[]; requestId: string; message: string; noteScope: string; includeNotes: boolean; visualContextId?: string; objectRef?: unknown }[] = []
  const captures: Record<string, any>[] = []; const visualContexts = new Map<string, any>()
  const requested: string[] = []; const unexpected: string[] = []; const errors: string[] = []
  const building = { id: ids.building, name: 'Kontextprov' }
  const documentVersion = (id: string, documentId: string, revision: string) => ({ id, documentId, revision, filename: `${id}.pdf`, pageCount: 1, status: 'ready', indexStatus: 'ready', createdAt: '2026-10-22T10:00:00Z' })
  const workspace = {
    building, levels: [], issues: [], jobs: [], conversations: [{ id: ids.conversation, title: 'Kontextprov' }, ...(options.otherConversation ? [{ id: 'other-conversation', title: 'Annan dialog' }] : [])],
    documents: options.modelOnly ? [] : [
      { id: ids.drawing, title: 'Planritning', kind: 'drawing', discipline: 'A', currentVersionId: ids.b, versions: [documentVersion(ids.a, ids.drawing, 'A'), documentVersion(ids.b, ids.drawing, 'B')] },
      { id: 'scope-report', title: 'OVK-protokoll', kind: 'report', discipline: 'V', currentVersionId: ids.report, versions: [documentVersion(ids.report, 'scope-report', 'C')] },
    ],
    models: options.withoutModel ? [] : [
      { id: ids.model, title: 'Arkitektur', discipline: 'A', currentVersionId: ids.currentModel, versions: [
        { id: ids.oldModel, modelId: ids.model, revision: 'A', filename: 'architecture-a.ifc', status: 'ready', indexGenerationId: 'historical-generation' },
        { id: ids.currentModel, modelId: ids.model, revision: 'B', filename: 'architecture-b.ifc', status: 'ready', indexGenerationId: `generation-${ids.currentModel}` },
      ] },
      { id: 'model-v', title: 'Ventilation', discipline: 'V', currentVersionId: ids.unloadedModel, versions: [
        { id: ids.unloadedModel, modelId: 'model-v', revision: 'V1', filename: 'ventilation.ifc', status: 'ready', indexGenerationId: `generation-${ids.unloadedModel}` },
      ] },
    ],
  }
  const messages = options.savedMessages ?? (options.modelCitation ? [{ id: 'saved-model-answer', role: 'assistant', content: 'Historisk vägg enligt modellrevision A. [1]', status: 'completed', mode: 'sources', citations: [
    { kind: 'model', documentId: ids.model, versionId: ids.oldModel, indexGenerationId: 'historical-generation', revision: 'A', filename: 'architecture-a.ifc', point: [0, 1, 0], objectId: 'old-wall', excerpt: 'Historisk vägg' },
  ] }] : options.invalidCitation ? [{ id: 'bad-source-answer', role: 'assistant', content: 'Dialogen [1]. Källa [2](http://127.0.0.1:5173/#source-2).', status: 'completed', mode: 'openai', citations: [] }] : [])
  page.on('pageerror', error => errors.push(error.message))
  await page.addInitScript(buildingId => { localStorage.setItem('bim.buildingId', buildingId); localStorage.setItem('bim.libraryOpen', 'true') }, ids.building)
  await page.route('**/auth/session', route => route.fulfill({ json: { authenticated: true, required: false } }))
  await page.route('**/api/v1/**', async route => {
    const path = new URL(route.request().url()).pathname.replace('/api/v1', '')
    requested.push(path)
    if (path === '/buildings') return route.fulfill({ json: [building] })
    if (path === '/capabilities') return route.fulfill({ json: { aiMode: 'sources', drawingToModel: false, reportAnalysis: 'sources', devEndpoints: false } })
    if (path === `/buildings/${ids.building}/workspace`) return route.fulfill({ json: workspace })
    if (path === `/conversations/${ids.conversation}/messages`) return route.fulfill({ json: messages })
    if (options.otherConversation && path === '/conversations/other-conversation/messages') return route.fulfill({ json: [] })
    const cancelled = messages.find(message => path === `/messages/${message.id}/cancel`)
    if (cancelled) { cancelled.status = 'interrupted'; return route.fulfill({ json: cancelled }) }
    if (/^\/messages\/streamed-[^/]+\/cancel$/.test(path)) return route.fulfill({ json: { id: path.split('/')[2], role: 'assistant', content: '', status: 'interrupted', citations: [] } })
    if (path === `/buildings/${ids.building}/visual-context`) {
      const capture = route.request().postDataJSON(); captures.push(capture)
      const imageBytes = Buffer.from(capture.imageDataUrl.split(',')[1], 'base64'); const id = `visual-${captures.length}`
      const { imageDataUrl: _image, ...metadata } = capture
      const context = { ...metadata, id, image: { sha256: createHash('sha256').update(imageBytes).digest('hex'), mimeType: 'image/png', width: imageBytes.readUInt32BE(16), height: imageBytes.readUInt32BE(20), byteSize: imageBytes.length, url: `/api/v1/visual-context/${id}/image` } }
      visualContexts.set(id, { context, imageBytes }); return route.fulfill({ json: context })
    }
    const visualMatch = path.match(/^\/visual-context\/([^/]+)(\/image)?$/)
    if (visualMatch && visualContexts.has(visualMatch[1])) {
      const saved = visualContexts.get(visualMatch[1])
      return route.fulfill(visualMatch[2] ? { contentType: 'image/png', body: saved.imageBytes } : { json: saved.context })
    }
    if (path === `/conversations/${ids.conversation}/messages/stream`) {
      const body = route.request().postDataJSON(); sent.push(body)
      const visualContext = body.visualContextId ? visualContexts.get(body.visualContextId)?.context : undefined
      const message = { visualContext, retryInput: body, id: `answer-${sent.length}`, role: 'assistant', content: 'Kontrollerat underlag.', status: options.visualFailure && sent.length === 1 ? 'interrupted' : 'completed', mode: 'sources', citations: visualContext ? [{ kind: 'visual', visualContextId: visualContext.id, title: 'Fryst bild' }] : [], requestId: body.requestId }
      if (options.visual) messages.push({ id: `user-${sent.length}`, role: 'user', content: body.message, status: 'completed', citations: [], requestId: body.requestId, visualContext }, message)
      return route.fulfill({ contentType: 'text/event-stream', body: `event: done\ndata: ${JSON.stringify({ conversationId: ids.conversation, messageId: message.id, requestId: body.requestId, message })}\n\n` })
    }
    const model = path.match(/^\/model-versions\/([^/]+)\/(manifest|artifact)$/)
    if (model) return route.fulfill({ json: modelArtifact(model[1]) })
    if (/^\/document-versions\/[^/]+\/file$/.test(path)) return route.fulfill({ contentType: 'application/pdf', body: pdf })
    if (/^\/document-versions\/[^/]+\/pages$/.test(path)) return route.fulfill({ json: [{ page: 1, width: 600, height: 800, rotation: 0, userUnit: 1, pdfToPage: [1, 0, 0, -1, 0, 800] }] })
    if (/^\/document-versions\/[^/]+\/pages\/1\/(annotations|measurements)$/.test(path)) return route.fulfill({ json: [] })
    if (/^\/document-versions\/[^/]+\/pages\/1\/calibration$/.test(path)) return route.fulfill({ json: null })
    unexpected.push(`${route.request().method()} ${path}`)
    return route.fulfill({ status: 404, json: { detail: 'Oväntat API-anrop i kontextprov' } })
  })
  await page.goto('/')
  if (!options.withoutModel) await expect(page.locator('.wb-model .wb-viewport-footer')).toContainText('1 modeller · 1 objekt', { timeout: 45_000 })
  await expect(page.getByLabel('Meddelande', { exact: true })).toBeEnabled()
  return { sent, requested, unexpected, errors, captures, visualContexts }
}

const chips = (page: Page) => page.locator('.chat-context-sources .context-chip')

for (const status of ['interrupted', 'streaming']) {
  test(`retry ${status} answer preserves old revision, answer and unsent draft`, async ({ page }) => {
    const savedMessages = [
      { id: 'old-question', role: 'user', content: 'Ursprungsfrågan', status: 'completed', citations: [], requestId: 'old-request' },
      { id: 'old-answer', role: 'assistant', content: 'Bevarat delsvar', status, citations: [], requestId: 'old-request',
        retryInput: { message: 'Ursprungsfrågan', noteScope: 'linked', includeNotes: true }, searchScope: { versionIds: [ids.a] } },
    ]
    const state = await workspaceFixture(page, { savedMessages, withoutModel: true })
    const input = page.getByLabel('Meddelande', { exact: true })
    await input.fill('Mitt oskickade utkast')
    await page.getByRole('button', { name: status === 'streaming' ? 'Avbryt och försök igen' : 'Försök igen', exact: true }).click()
    await expect(page.locator('.chat-message.assistant').last()).toContainText('Kontrollerat underlag.')
    await expect(page.locator('.chat-message.assistant').first()).toContainText('Bevarat delsvar')
    await expect(input).toHaveValue('Mitt oskickade utkast')
    expect(state.sent).toHaveLength(1)
    expect(state.sent[0]).toMatchObject({ message: 'Ursprungsfrågan', versionIds: [ids.a] })
    expect(state.sent[0].requestId).not.toBe('old-request')
    expect(state.requested.includes('/messages/old-answer/cancel')).toBe(status === 'streaming')
    expect(state.unexpected).toEqual([]); expect(state.errors).toEqual([])
  })
}

test('legacy interrupted answer with unknown scope asks for explicit new question', async ({ page }) => {
  const state = await workspaceFixture(page, { withoutModel: true, savedMessages: [
    { id: 'old-answer', role: 'assistant', content: 'Bevarat delsvar', status: 'interrupted', citations: [] },
  ] })
  await expect(page.getByText('Frågans ursprungliga urval saknas. Skriv frågan igen och välj underlag.')).toBeVisible()
  await expect(page.getByRole('button', { name: 'Försök igen', exact: true })).toHaveCount(0)
  expect(state.sent).toHaveLength(0)
})

test('leaving conversation during retry cancellation never sends the old question', async ({ page }) => {
  const answer = { id: 'old-answer', role: 'assistant', content: 'Delsvar', status: 'streaming', citations: [], requestId: 'old-request', retryInput: { message: 'Gammal fråga', versionIds: [ids.a] } }
  const state = await workspaceFixture(page, { withoutModel: true, otherConversation: true, savedMessages: [answer] })
  let release!: () => void
  const gate = new Promise<void>(resolve => { release = resolve })
  let cancelling = false
  await page.route('**/api/v1/messages/old-answer/cancel', async route => {
    cancelling = true
    await gate
    await route.fulfill({ json: { ...answer, status: 'interrupted' } })
  })
  await page.getByRole('button', { name: 'Avbryt och försök igen', exact: true }).click()
  await expect.poll(() => cancelling).toBe(true)
  await page.getByLabel('Konversation', { exact: true }).selectOption('other-conversation')
  await expect(page.getByLabel('Konversation', { exact: true })).toHaveValue('other-conversation')
  release()
  await expect(page.locator('.chat-empty')).toBeVisible()
  await expect(page.getByRole('button', { name: 'Stoppa svar', exact: true })).toHaveCount(0)
  expect(state.sent).toHaveLength(0)
  expect(state.unexpected).toEqual([]); expect(state.errors).toEqual([])
})

const removeChip = (page: Page, title: string) => page.getByRole('button', { name: `Ta bort ${title} från chattkontext`, exact: true })
async function openDrawing(page: Page, revision = ids.b) {
  await page.locator('.document-open').filter({ hasText: 'Planritning' }).click()
  if (revision !== ids.b) await page.getByRole('combobox', { name: 'Aktiv dokumentrevision', exact: true }).selectOption(revision)
  await expect(page.getByRole('combobox', { name: 'Aktiv dokumentrevision', exact: true })).toHaveValue(revision)
  await expect(page.locator('.wb-pdf:visible canvas')).toBeVisible()
}
async function chooseScope(page: Page, mode: string, close = true) {
  const toggle = page.getByRole('button', { name: 'Välj underlag för frågan', exact: true })
  if (await toggle.getAttribute('aria-expanded') !== 'true') await toggle.click()
  const picker = page.locator('.scope-picker')
  await picker.getByRole('radio', { name: new RegExp(`^${mode}(?:\\s|$)`) }).check()
  if (close) await picker.getByRole('button', { name: 'Klart', exact: true }).click()
  return picker
}
async function sendText(page: Page) {
  const remove = page.getByRole('button', { name: 'Ta bort bilden från frågan', exact: true })
  if (await remove.isVisible()) await remove.click()
  await page.getByRole('button', { name: 'Skicka meddelande', exact: true }).click()
}
async function send(page: Page, text: string) {
  await page.getByLabel('Meddelande', { exact: true }).fill(text)
  await sendText(page)
  await expect(page.getByRole('button', { name: 'Stoppa svar', exact: true })).toHaveCount(0)
}

test('aktiv PDF-revision följer fliken och låses när frågan skrivs', async ({ page }) => {
  const state = await workspaceFixture(page)
  await expect(removeChip(page, 'Arkitektur · B')).toBeVisible()
  await openDrawing(page, ids.a)
  await expect(chips(page)).toHaveCount(1)
  await expect(removeChip(page, 'Planritning · A')).toBeVisible()
  await page.getByLabel('Meddelande', { exact: true }).fill('Vad står i denna revision?')
  await page.getByRole('tab', { name: 'Samordnad modell', exact: true }).click()
  await expect(page.getByText('Kontext låst för utkastet', { exact: true })).toBeVisible()
  await expect(removeChip(page, 'Planritning · A')).toBeVisible()
  await sendText(page)
  await expect.poll(() => state.sent.length).toBe(1)
  expect(state.sent[0].versionIds).toEqual([ids.a])
  await expect(removeChip(page, 'Arkitektur · B')).toBeVisible()
  expect(state.unexpected).toEqual([]); expect(state.errors).toEqual([])
})

test('hela projektet når oladdade underlag; öppna flikar behåller exakta revisioner', async ({ page }) => {
  const state = await workspaceFixture(page)
  const ventilation = page.getByRole('complementary', { name: 'Projektbibliotek' }).getByRole('checkbox', { name: 'Visa Ventilation i samordnad vy', exact: true })
  await expect(ventilation).not.toBeChecked()
  await openDrawing(page, ids.a)
  const picker = await chooseScope(page, 'Allt projektinnehåll', false)
  await expect(picker.getByRole('checkbox', { name: 'Ventilation · V1', exact: true })).toBeEnabled()
  await expect(picker.getByRole('checkbox', { name: 'OVK-protokoll · C', exact: true })).toBeEnabled()
  await page.screenshot({ path: '/private/tmp/bim-chat-context-project-picker.png', fullPage: true })
  await picker.getByRole('button', { name: 'Klart', exact: true }).click()
  await expect(chips(page)).toHaveCount(4)
  for (const name of ['Planritning · B', 'OVK-protokoll · C', 'Arkitektur · B', 'Ventilation · V1']) await expect(removeChip(page, name)).toBeVisible()
  await page.setViewportSize({ width: 390, height: 844 })
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy()
  for (const chip of await chips(page).all()) {
    const box = (await chip.boundingBox())!
    expect(box.x).toBeGreaterThanOrEqual(0); expect(box.x + box.width).toBeLessThanOrEqual(390)
  }
  await page.setViewportSize({ width: 1512, height: 982 })
  await send(page, 'Sammanfatta projektet')
  await expect.poll(() => state.sent.length).toBe(1)
  expect([...state.sent[0].versionIds].sort()).toEqual(currentProject)
  expect(state.requested.some(path => path.startsWith(`/model-versions/${ids.unloadedModel}/`))).toBeFalsy()
  expect(state.requested).not.toContain(`/document-versions/${ids.report}/file`)
  await chooseScope(page, 'Öppna flikar')
  await expect(chips(page)).toHaveCount(3)
  for (const name of ['Planritning · A', 'Planritning · B', 'Arkitektur · B']) await expect(removeChip(page, name)).toBeVisible()
  await send(page, 'Jämför öppna revisioner')
  await expect.poll(() => state.sent.length).toBe(2)
  expect([...state.sent[1].versionIds].sort()).toEqual([ids.a, ids.b, ids.currentModel].sort())
  expect(state.unexpected).toEqual([]); expect(state.errors).toEqual([])
})

test('eget urval och borttagna brickor bevaras vid flikbyte', async ({ page }) => {
  const state = await workspaceFixture(page)
  await openDrawing(page)
  const picker = await chooseScope(page, 'Eget urval', false)
  await picker.getByRole('checkbox', { name: 'OVK-protokoll · C', exact: true }).check()
  await picker.getByRole('button', { name: 'Klart', exact: true }).click()
  await removeChip(page, 'Planritning · B').click()
  await page.getByRole('tab', { name: 'Samordnad modell', exact: true }).click()
  await expect(chips(page)).toHaveCount(1)
  await expect(removeChip(page, 'OVK-protokoll · C')).toBeVisible()
  await send(page, 'Kontrollera ventilationen')
  await expect.poll(() => state.sent.length).toBe(1)
  expect(state.sent[0].versionIds).toEqual([ids.report])
  await removeChip(page, 'OVK-protokoll · C').click()
  await expect(chips(page)).toHaveCount(0)
  await page.getByLabel('Meddelande', { exact: true }).fill('Fråga efter borttaget sista underlag')
  await expect(page.getByRole('button', { name: 'Skicka meddelande', exact: true })).toBeDisabled()
  expect(state.sent).toHaveLength(1)
  await page.getByLabel('Meddelande', { exact: true }).fill('')
  await chooseScope(page, 'Allt projektinnehåll')
  await expect(chips(page)).toHaveCount(4)
  const empty = await chooseScope(page, 'Eget urval', false)
  for (const checkbox of await empty.getByRole('checkbox').all()) if (await checkbox.isChecked()) await checkbox.uncheck()
  await empty.getByRole('button', { name: 'Klart', exact: true }).click()
  await expect(chips(page)).toHaveCount(0)
  await page.getByLabel('Meddelande', { exact: true }).fill('Fråga utan underlag')
  await expect(page.getByRole('button', { name: 'Skicka meddelande', exact: true })).toBeDisabled()
  expect(state.sent).toHaveLength(1)
  expect(state.unexpected).toEqual([]); expect(state.errors).toEqual([])
})

test('modellprojekt visar valbara modeller och modellkälla öppnar historisk revision', async ({ page }) => {
  const state = await workspaceFixture(page, { modelOnly: true, modelCitation: true })
  // A geometric pick from B must not leak into a new issue after opening citation A.
  const canvas = page.locator('.wb-model-canvas')
  const bounds = (await canvas.boundingBox())!
  await canvas.click({ position: { x: bounds.width / 2, y: bounds.height / 2 } })
  await expect(page.locator('.wb-model-selection')).toContainText('Aktuell vägg')
  const picker = await chooseScope(page, 'Allt projektinnehåll', false)
  await expect(picker).not.toContainText('Inga dokument uppladdade.')
  await expect(picker.getByRole('checkbox', { name: 'Arkitektur · A', exact: true })).toBeEnabled()
  await expect(picker.getByRole('checkbox', { name: 'Ventilation · V1', exact: true })).toBeEnabled()
  await page.screenshot({ path: '/private/tmp/bim-chat-context-model-picker.png', fullPage: true })
  await picker.getByRole('button', { name: 'Klart', exact: true }).click()
  await chooseScope(page, 'Aktuell flik')
  await page.getByRole('button', { name: 'Byggnadsöversikt', exact: true }).click()
  await expect(page.getByRole('main', { name: 'Byggnadsöversikt' })).toBeVisible()
  await page.getByText('Källor · 1', { exact: true }).click()
  await page.locator('.chat-panel .source-card').filter({ hasText: 'Arkitektur · A' }).click()
  await expect(page.getByRole('main', { name: 'Byggnadsöversikt' })).toHaveCount(0)
  await expect(page.locator('.workspace-workarea')).toBeVisible()
  await expect.poll(() => state.requested.includes(`/model-versions/${ids.oldModel}/manifest`)).toBeTruthy()
  await expect.poll(() => state.requested.includes(`/model-versions/${ids.oldModel}/artifact`)).toBeTruthy()
  await expect(page.locator('.wb-model-selection')).toContainText('Historisk vägg')
  await expect(chips(page)).toHaveCount(1)
  await expect(removeChip(page, 'Arkitektur · A')).toBeVisible()
  await send(page, 'Beskriv den öppnade modellen')
  await expect.poll(() => state.sent.length).toBe(1)
  expect(state.sent[0].versionIds).toEqual([ids.oldModel])
  await page.getByRole('button', { name: 'Nytt problem', exact: true }).click()
  const editor = page.getByRole('complementary', { name: 'Nytt problem', exact: true })
  await expect(editor.locator('.location-capture')).toContainText('Välj en plats')
  await expect(editor.locator('.location-capture')).not.toHaveClass(/has-location/)
  await expect(editor.locator('.pending-file')).toHaveCount(0)
  expect(state.unexpected).toEqual([]); expect(state.errors).toEqual([])
})

test('misslyckat modellbyte behåller visad revisions kontext', async ({ page }) => {
  const state = await workspaceFixture(page, { modelOnly: true, modelCitation: true })
  await page.route(`**/api/v1/model-versions/${ids.oldModel}/artifact?generationId=*`, route => route.fulfill({ status: 503, json: { detail: 'Avsiktligt modellfel' } }))
  await page.getByText('Källor · 1', { exact: true }).click()
  await page.locator('.chat-panel .source-card').filter({ hasText: 'Arkitektur · A' }).click()
  await expect(page.locator('.wb-viewport-error')).toContainText('Föregående fungerande vy behålls.')
  await expect(chips(page)).toHaveCount(1)
  await expect(removeChip(page, 'Arkitektur · B')).toBeVisible()
  await expect(removeChip(page, 'Arkitektur · A')).toHaveCount(0)
  await send(page, 'Vad visas i modellen?')
  await expect.poll(() => state.sent.length).toBe(1)
  expect(state.sent[0].versionIds).toEqual([ids.currentModel])
  expect(state.unexpected).toEqual([]); expect(state.errors).toEqual([])
})


test('kontext ersätter ärendeval och följer frågan utan extra reglage', async ({ page }) => {
  const state = await workspaceFixture(page)
  await expect(page.getByLabel('Ärendeurval', { exact: true })).toHaveCount(0)
  await expect(page.getByLabel('Sök i anteckningar', { exact: true })).toHaveCount(0)
  await expect(page.getByRole('button', { name: 'Visa rapporterade problem', exact: true })).toHaveCount(0)
  await expect(page.locator('.chat-context-bar')).toContainText('Kontext')
  await send(page, 'Vilka rapporterade problem finns?')
  await expect.poll(() => state.sent.length).toBe(1)
  expect(state.sent[0]).toMatchObject({ noteScope: 'auto', includeNotes: true, versionIds: [ids.currentModel] })
  await openDrawing(page)
  await send(page, 'vilka raporterad problem ser du?')
  expect(state.sent[1]).toMatchObject({ noteScope: 'auto', includeNotes: true, versionIds: [ids.b] })
  await chooseScope(page, 'Eget urval')
  await send(page, 'Vilka rapporterade problem finns?')
  expect(state.sent[2]).toMatchObject({ noteScope: 'linked', includeNotes: true, versionIds: [ids.b] })
  await chooseScope(page, 'Aktuell flik')
  await page.setViewportSize({ width: 390, height: 844 })
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy()
  await page.screenshot({ path: '/private/tmp/bim-context-auto-mobile.png', fullPage: true })
  await page.setViewportSize({ width: 1512, height: 982 })
  await page.screenshot({ path: '/private/tmp/bim-context-auto-desktop.png', fullPage: true })
  expect(state.unexpected).toEqual([]); expect(state.errors).toEqual([])
})

test('gamla påhittade källnummer ger inga klickbara länkar', async ({ page }) => {
  const state = await workspaceFixture(page, { invalidCitation: true })
  const answer = page.locator('.chat-message.assistant .message-content')
  await expect(answer).toContainText('Dialogen 1')
  await expect(answer.locator('a')).toHaveCount(0)
  await expect(answer.locator('.inline-citation')).toHaveCount(0)
  await expect(answer.locator('[title="Hänvisningen saknar giltig källa"]')).toHaveCount(2)
  expect(state.unexpected).toEqual([]); expect(state.errors).toEqual([])
})

const frozenEvidence = {
  mode: 'openai',
  citations: [{ kind: 'model', documentId: ids.model, versionId: ids.currentModel, title: 'Arkitektur vid frågan', revision: 'B', objectId: 'pump-12', index: 1, excerpt: 'Sparad modelluppgift.' }],
  searchScope: {
    versionIds: [ids.currentModel, ids.report], includeNotes: true, noteScope: 'linked', objectRef: { versionId: ids.currentModel, objectId: 'pump-12' },
    files: [{ versionId: ids.currentModel, title: 'Arkitektur vid frågan', revision: 'B', kind: 'model' }, { versionId: ids.report, title: 'OVK vid frågan', revision: 'C', kind: 'report' }],
  },
  searchCoverage: { returnedCount: 1, resultLimit: 1, truncated: true, noteCount: 2,
    files: [{ versionId: ids.currentModel, kind: 'model', status: 'manifest-only', limitation: 'Endast modelluppgifter; ingen geometrisk felanalys.' }, { versionId: ids.report, kind: 'report', status: 'text-only', pagesWithoutText: [2, 3] }],
    noteContent: 'Anteckningar är användaruppgifter.', attachmentContent: 'Innehåll i filbilagor är inte indexerat.' },
  issueContext: { id: 'selected-issue', title: 'Pumpens sparade problem', entityRevision: 4 },
}

async function holdChatStream(page: Page) {
  await page.evaluate(evidence => {
    const originalFetch = window.fetch
    window.fetch = (input, init) => {
      if (!String(input).endsWith('/messages/stream')) return originalFetch(input, init)
      const body = JSON.parse(String(init?.body))
      const message = { id: `streamed-${body.requestId}`, role: 'assistant', status: 'completed', content: 'Ett svar med fryst underlag. [1]', requestId: body.requestId, ...evidence }
      const identity = { conversationId: 'scope-conversation', messageId: message.id, requestId: body.requestId }
      return Promise.resolve(new Response(new ReadableStream({ start(controller) {
        const frame = (event: string, data: unknown) => controller.enqueue(new TextEncoder().encode(`event: ${event}\ndata: ${JSON.stringify(data)}\n\n`))
        frame('citations', { ...identity, ...evidence })
        ;(window as unknown as { finishChat: () => unknown }).finishChat = () => {
          frame('done', { ...identity, status: 'completed', message }); controller.close(); return message
        }
      } }), { headers: { 'Content-Type': 'text/event-stream' } }))
    }
  }, frozenEvidence)
}

test('fryst sökurval och rutinvarningar finns i stängda detaljer efter svarstext', async ({ page }) => {
  const savedMessages: Record<string, unknown>[] = []
  const state = await workspaceFixture(page, { savedMessages, withoutModel: true })
  await chooseScope(page, 'Allt projektinnehåll')
  await holdChatStream(page)
  await page.getByLabel('Meddelande', { exact: true }).fill('Beskriv pumpen')
  await sendText(page)
  const answer = page.locator('.chat-message.assistant').last()
  await expect(page.getByRole('button', { name: 'Stoppa svar', exact: true })).toBeVisible()
  await expect(answer.locator('.message-content')).toHaveText('Söker i underlagen…')
  await expect(answer).toContainText('Källistan är begränsad: 1 träff visas')
  await expect(answer).toContainText('2 sidor saknar sökbar text')
  await expect(answer.getByText('2 sidor saknar sökbar text.', { exact: true })).toBeHidden()
  await expect(answer.locator('.message-evidence-details')).not.toHaveAttribute('open', '')
  await answer.getByText('Underlag och begränsningar', { exact: true }).click()
  const detail = answer.locator('.message-evidence-details')
  await expect(detail).toContainText('Arkitektur vid frågan · B')
  await expect(detail).toContainText('OVK vid frågan · C')
  await expect(detail).toContainText('Valt objekt: pump-12')
  await expect(detail).toContainText('Pumpens sparade problem · sparad revision 4')
  await expect(detail).toContainText('Innehåll i filbilagor är inte indexerat')
  await answer.getByText('Källor · 1', { exact: true }).click()
  await expect(answer.locator('.source-card')).toContainText('Arkitektur vid frågan · B')
  await openDrawing(page)
  await expect(removeChip(page, 'Planritning · B')).toBeVisible()
  await expect(detail).toContainText('Arkitektur vid frågan · B')
  await expect(detail).not.toContainText('Planritning')
  const saved = await page.evaluate(() => (window as unknown as { finishChat: () => Record<string, unknown> }).finishChat())
  savedMessages.push(saved)
  await expect(answer.locator('.message-content')).toContainText('Ett svar med fryst underlag')
  await expect(answer).toContainText('Svarets fullständighet är inte verifierad')
  await page.reload()
  await expect(page.locator('.chat-message.assistant')).toContainText('Källistan är begränsad')
  await page.getByText('Underlag och begränsningar', { exact: true }).click()
  await expect(page.locator('.message-evidence-details')).toContainText('OVK vid frågan · C')
  await page.screenshot({ path: '/private/tmp/bim-chat-expectations-desktop.png', fullPage: true })
  await page.setViewportSize({ width: 390, height: 844 })
  await expect(page.locator('.chat-knowledge')).toHaveCount(0)
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy()
  await page.locator('.chat-panel').screenshot({ path: '/private/tmp/bim-chat-expectations-mobile.png' })
  expect(state.unexpected).toEqual([]); expect(state.errors).toEqual([])
})

test('stopp behåller källunderlaget och märker svaret ofullständigt', async ({ page }) => {
  const state = await workspaceFixture(page, { withoutModel: true })
  await chooseScope(page, 'Allt projektinnehåll')
  await holdChatStream(page)
  await page.getByLabel('Meddelande', { exact: true }).fill('Beskriv pumpen')
  await sendText(page)
  await page.getByRole('button', { name: 'Stoppa svar', exact: true }).click()
  const answer = page.locator('.chat-message.assistant').last()
  await expect(answer).toContainText('Ofullständigt svar. Svaret stoppades.')
  await expect(answer).toContainText('Källor · 1')
  expect(state.unexpected).toEqual([]); expect(state.errors).toEqual([])
})

test('sparade svar skiljer fel, längdgräns och okänd täckning från avslutad transport', async ({ page }) => {
  const saved = (id: string, status: string, extra = {}) => ({ id, role: 'assistant', status, content: `Svar ${id}`, ...frozenEvidence, ...extra })
  const state = await workspaceFixture(page, { withoutModel: true, savedMessages: [
    saved('failed', 'failed'), saved('length', 'incomplete', { incompleteReason: 'length' }),
    saved('filter', 'incomplete', { incompleteReason: 'content_filter' }),
    saved('complete', 'completed', { searchCoverage: { ...frozenEvidence.searchCoverage, truncated: false } }),
    { id: 'legacy', role: 'assistant', content: 'Äldre svar', status: 'completed', citations: [] },
    saved('calculation', 'completed', { mode: 'calculation', citations: [], issueContext: null, searchCoverage: { queryKind: 'structured', files: [{ versionId: ids.currentModel, kind: 'model', status: 'ifc-products' }] } }),
  ] })
  const answers = page.locator('.chat-message.assistant')
  await expect(answers.nth(0)).toContainText('Ofullständigt svar. Svaret kunde inte slutföras.')
  await expect(answers.nth(1)).toContainText('Ofullständigt svar. Svaret nådde sin längdgräns.')
  await expect(answers.nth(2)).toContainText('Ofullständigt svar. Svaret avbröts av AI-tjänstens innehållsfilter.')
  await expect(answers.nth(3)).toContainText('Svarets fullständighet är inte verifierad')
  await expect(answers.nth(3)).not.toContainText('Källistan är begränsad')
  await expect(answers.nth(4)).toContainText('Täckning okänd för detta svar')
  await expect(answers.nth(4)).toContainText('Inga källutdrag är sparade för svaret')
  await expect(answers.nth(5).locator('.assistant-label')).toHaveText('Modellberäkning')
  await answers.nth(5).getByText('Underlag och begränsningar', { exact: true }).click()
  await expect(answers.nth(5)).toContainText('Modelluppgifter; ingen geometrisk felanalys')
  await expect(answers.nth(5)).not.toContainText('Sökbar dokumenttext')
  expect(state.unexpected).toEqual([]); expect(state.errors).toEqual([])
})


test('översiktschatt behåller samtal, skrivfält och fryst revision vid filtrering', async ({ page }) => {
  const state = await workspaceFixture(page)
  await openDrawing(page, ids.a)
  const input = page.getByLabel('Meddelande', { exact: true })
  const originalInput = await input.elementHandle()
  await input.fill('Vad står i revision A?')
  await page.getByRole('button', { name: 'Byggnadsöversikt', exact: true }).click()
  const overview = page.getByRole('main', { name: 'Byggnadsöversikt' })
  await expect(overview).toBeVisible()
  await expect(input).toBeVisible()
  expect(await input.evaluate((element, original) => element === original, originalInput)).toBe(true)
  await overview.getByLabel('Sök i byggnadens filer').fill('OVK')
  await expect(overview.getByRole('article')).toHaveCount(1)
  await expect(removeChip(page, 'Planritning · A')).toBeVisible()
  await expect(input).toHaveValue('Vad står i revision A?')
  await sendText(page)
  await expect.poll(() => state.sent.length).toBe(1)
  expect(state.sent[0].versionIds).toEqual([ids.a])
  await expect(page.locator('.chat-message.assistant')).toContainText('Kontrollerat underlag.')
  await expect(overview).toBeVisible()
  await input.fill('Fortsättning från översikten')
  await page.getByRole('button', { name: 'Till arbetsytan', exact: true }).click()
  await expect(input).toHaveValue('Fortsättning från översikten')
  await expect(page.locator('.chat-message.assistant')).toContainText('Kontrollerat underlag.')
  expect(await input.evaluate((element, original) => element === original, originalInput)).toBe(true)
  expect(state.unexpected).toEqual([]); expect(state.errors).toEqual([])
})

async function sendWithImage(page: Page, text: string) {
  await page.getByLabel('Meddelande', { exact: true }).fill(text)
  await page.getByRole('button', { name: 'Skicka meddelande', exact: true }).click()
  await expect(page.getByRole('button', { name: 'Stoppa svar', exact: true })).toHaveCount(0)
}
async function moveModelCamera(page: Page) {
  const box = (await page.locator('.wb-model canvas').boundingBox())!
  await page.mouse.move(box.x + box.width * .65, box.y + box.height * .6)
  await page.mouse.down(); await page.mouse.move(box.x + box.width * .8, box.y + box.height * .72, { steps: 12 }); await page.mouse.up()
}

test('visual model messages freeze fresh pixels, camera and generations; replay opens the same image', async ({ page }) => {
  const state = await workspaceFixture(page, { visual: true })
  await expect(page.getByAltText('Förhandsbild av aktuell vy')).toBeVisible()
  await sendWithImage(page, 'Vad ser du här?')
  await expect.poll(() => state.captures.length).toBe(1)
  expect(state.captures[0].models).toEqual([{ versionId: ids.currentModel, indexGenerationId: `generation-${ids.currentModel}` }])
  expect(state.captures[0].camera.projection).toBe('perspective')
  expect(state.captures[0].filters.annotationsInImage).toBe(false)
  expect(state.sent[0].visualContextId).toBe('visual-1')
  const frozenPixels = state.visualContexts.get('visual-1').context.image.sha256
  await page.screenshot({ path: '/private/tmp/bim-visual-chat-desktop.png', fullPage: true })
  await page.setViewportSize({ width: 390, height: 844 })
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy()
  await page.locator('.chat-messages').evaluate(element => { element.scrollTop = element.scrollHeight })
  await page.screenshot({ path: '/private/tmp/bim-visual-chat-mobile.png', fullPage: true })
  await page.setViewportSize({ width: 1512, height: 982 })
  await moveModelCamera(page)
  await sendWithImage(page, 'Vad syns från denna vinkel?')
  await expect.poll(() => state.captures.length).toBe(2)
  expect(state.captures[1].camera.eye).not.toEqual(state.captures[0].camera.eye)
  expect(state.visualContexts.get('visual-2').context.image.sha256).not.toBe(frozenPixels)
  await page.reload()
  await expect(page.getByAltText('Fryst bild från frågan')).toHaveCount(2)
  await page.getByRole('button', { name: 'Öppna bild från frågan', exact: true }).first().click()
  await expect(page.locator('.visual-evidence img')).toHaveAttribute('src', '/api/v1/visual-context/visual-1/image')
  await page.locator('.visual-evidence summary').click()
  await expect(page.locator('.visual-evidence')).toContainText(frozenPixels)
  await page.screenshot({ path: '/private/tmp/bim-visual-chat-history.png', fullPage: true })
  expect(state.unexpected).toEqual([]); expect(state.errors).toEqual([])
})

test('visual capture refuses extra model pixels outside manually selected files', async ({ page }) => {
  const state = await workspaceFixture(page, { visual: true })
  await page.getByRole('checkbox', { name: 'Visa Ventilation i samordnad vy', exact: true }).check()
  await expect(page.locator('.wb-model .wb-viewport-footer')).toContainText('2 modeller · 2 objekt')
  await chooseScope(page, 'Allt projektinnehåll')
  await removeChip(page, 'Ventilation · V1').click()
  await sendWithImage(page, 'Vad ser du i vyn?')
  await expect(page.getByRole('alert')).toContainText('Vyn visar filer utanför frågans urval')
  expect(state.captures).toHaveLength(0); expect(state.sent).toHaveLength(0)
  await expect(page.getByLabel('Meddelande', { exact: true })).toHaveValue('Vad ser du i vyn?')
  await sendText(page)
  await expect.poll(() => state.sent.length).toBe(1)
  expect(state.sent[0].visualContextId).toBeUndefined()
  expect(state.unexpected).toEqual([]); expect(state.errors).toEqual([])
})

test('PDF capture freezes exact revision, current physical page, rotation and full-page crop', async ({ page }) => {
  const state = await workspaceFixture(page, { visual: true })
  await openDrawing(page, ids.a)
  await page.getByRole('button', { name: 'Rotera sidan', exact: true }).click()
  await expect(page.getByAltText('Förhandsbild av aktuell vy')).toBeVisible()
  await sendWithImage(page, 'Tolka symbolerna på denna ritning.')
  await expect.poll(() => state.captures.length).toBe(1)
  expect(state.captures[0]).toMatchObject({ kind: 'drawing', models: [], drawing: { versionId: ids.a, page: 1, rotation: 90, crop: [0, 0, 600, 800] }, filters: { fullPage: true, annotationsInImage: false } })
  const context = state.visualContexts.get('visual-1').context
  expect(context.image.width).toBeGreaterThan(context.image.height)
  expect(context.image.byteSize).toBeGreaterThan(1000)
  await page.getByRole('button', { name: 'Öppna bild från frågan', exact: true }).click()
  await expect(page.locator('.visual-evidence')).toContainText('sida 1 · 90° · hela sidan')
  expect(state.unexpected).toEqual([]); expect(state.errors).toEqual([])
})

test('hidden overview sends no old viewport image and image can be removed explicitly', async ({ page }) => {
  const state = await workspaceFixture(page, { visual: true })
  await page.getByRole('button', { name: 'Byggnadsöversikt', exact: true }).click()
  await expect(page.getByLabel('Bildkontext', { exact: true })).toHaveCount(0)
  await sendWithImage(page, 'Sammanfatta projektets underlag.')
  expect(state.sent[0].visualContextId).toBeUndefined(); expect(state.captures).toHaveLength(0)
  await page.getByRole('button', { name: 'Arbetsyta', exact: true }).click()
  await page.getByRole('button', { name: 'Ta bort bilden från frågan', exact: true }).click()
  await sendWithImage(page, 'Räkna modellens väggar.')
  expect(state.sent[1].visualContextId).toBeUndefined(); expect(state.captures).toHaveLength(0)
  expect(state.unexpected).toEqual([]); expect(state.errors).toEqual([])
})

test('retry after camera movement preserves frozen image reference and original artifact', async ({ page }) => {
  const state = await workspaceFixture(page, { visual: true, visualFailure: true })
  await sendWithImage(page, 'Vad visar bilden?')
  await expect(page.getByRole('button', { name: 'Försök igen', exact: true })).toBeVisible()
  await moveModelCamera(page)
  await page.getByRole('button', { name: 'Försök igen', exact: true }).click()
  await expect.poll(() => state.sent.length).toBe(2)
  expect(state.captures).toHaveLength(1)
  expect(state.sent[0].visualContextId).toBe('visual-1')
  expect(state.sent[1].visualContextId).toBe('visual-1')
  expect(state.sent[1].requestId).not.toBe(state.sent[0].requestId)
  expect(state.unexpected).toEqual([]); expect(state.errors).toEqual([])
})

test('visual local issue question keeps selected object; supported whole-model count clears it', async ({ page }) => {
  const state = await workspaceFixture(page, { visual: true })
  await page.getByRole('button', { name: 'Objekt', exact: true }).click()
  await page.locator('.wb-model-objects button').filter({ hasText: 'Aktuell vägg' }).click()
  await expect(page.getByRole('button', { name: 'Ta bort objekt från sökurval', exact: true })).toBeVisible()
  await sendWithImage(page, 'Vilka rapporterade problem finns för detta objekt?')
  expect(state.sent[0].objectRef).toEqual({ versionId: ids.currentModel, objectId: 'current-wall', indexGenerationId: `generation-${ids.currentModel}` })
  expect(state.captures[0].selectedObject).toEqual(state.sent[0].objectRef)
  await sendWithImage(page, 'Hur många fönster finns?')
  expect(state.sent[1].objectRef).toBeUndefined()
  expect(state.captures[1].selectedObject).toEqual(state.sent[0].objectRef)
  await sendWithImage(page, 'Hur många rör finns och ser du problem med rören?')
  expect(state.sent[2].objectRef).toBeUndefined()
  expect(state.captures[2].selectedObject).toEqual(state.sent[0].objectRef)
  expect(state.unexpected).toEqual([]); expect(state.errors).toEqual([])
})
