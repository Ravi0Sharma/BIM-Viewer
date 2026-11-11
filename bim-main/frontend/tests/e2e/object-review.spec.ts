import { expect, test, type Page } from '@playwright/test'

const modelRef = { versionId: 'review-v1', indexGenerationId: 'review-g1', documentId: 'review-model', title: 'Arkitektur', revision: 'R1', filename: 'a.ifc' }
const ref = (objectId: string) => ({ versionId: modelRef.versionId, indexGenerationId: modelRef.indexGenerationId, objectId })
const geometry = { id: 'door-0', name: 'Dörr 0', type: 'IfcDoor', levelId: 'floor-2', positions: [-1, 0, 0, 1, 0, 0, 1, 2, 0, -1, 2, 0], indices: [0, 2, 1, 0, 3, 2] }
const manifest = { format: 'mesh-json', indexGenerationId: modelRef.indexGenerationId, levels: [{ id: 'floor-2', name: 'Plan 2' }], objects: [geometry, { ...geometry, id: 'context-wall', name: 'Bakgrundsvägg', type: 'IfcWall' }] }
const baseQuery = { objectTypes: ['IfcDoor'], modelLevels: [{ versionId: modelRef.versionId, indexGenerationId: modelRef.indexGenerationId, levelId: 'floor-2' }], properties: [{ path: 'Pset_DoorCommon.FireRating', operator: 'missing' }] }
const allRows = Array.from({ length: 107 }, (_, i) => ({ ...ref(`door-${i}`), name: `Dörr ${i}`, type: 'IfcDoor', level: 'Plan 2', renderable: i === 0, assessment: 'Saknas eller är tomt i indexet' }))

async function fixture(page: Page, withMessage = false) {
  const requests: Record<string, any>[] = []; const unexpected: string[] = []; const errors: string[] = []
  const snapshots = new Map<string, any>()
  const workspace = { building: { id: 'review-building', name: 'Granskningsprov' }, levels: [], documents: [], issues: [], jobs: [], conversations: withMessage ? [{ id: 'review-conversation', title: 'Antal dörrar' }] : [], models: [
    { id: modelRef.documentId, title: modelRef.title, discipline: 'A', currentVersionId: modelRef.versionId,
      versions: [{ id: modelRef.versionId, modelId: modelRef.documentId, revision: 'R1', filename: 'a.ifc', status: 'ready', indexStatus: 'ready', indexGenerationId: modelRef.indexGenerationId }] },
  ] }
  page.on('pageerror', error => errors.push(error.message))
  await page.addInitScript(() => { localStorage.setItem('bim.buildingId', 'review-building'); localStorage.setItem('bim.libraryOpen', 'false') })
  await page.route('**/auth/session', route => route.fulfill({ json: { authenticated: true, required: false } }))
  await page.route('**/api/v1/**', async route => {
    const url = new URL(route.request().url()); const path = url.pathname.replace('/api/v1', ''); const method = route.request().method()
    if (path === '/buildings') return route.fulfill({ json: [workspace.building] })
    if (path === '/conversations/review-conversation/messages') return route.fulfill({ json: [{
      id: 'answer', role: 'assistant', content: '107 dörrar i urvalet.', status: 'completed', citations: [], mode: 'calculation',
      retryInput: { message: 'Hur många dörrar finns?', versionIds: [modelRef.versionId] },
      searchScope: { versionIds: [modelRef.versionId], generations: [{ versionId: modelRef.versionId, indexGenerationId: modelRef.indexGenerationId }],
        files: [{ versionId: modelRef.versionId, title: modelRef.title, revision: 'R1', kind: 'model' }], structuredQuery: { objectTypes: ['IfcDoor'] } },
    }] })
    if (path === '/capabilities') return route.fulfill({ json: { devEndpoints: false } })
    if (path.endsWith('/workspace')) return route.fulfill({ json: workspace })
    if (/^\/model-versions\/.+\/(manifest|artifact)$/.test(path)) return route.fulfill({ json: manifest })
    const root = '/buildings/review-building/object-reviews'
    if (path === root && method === 'POST') {
      const body = route.request().postDataJSON(); requests.push(body)
      const id = `review-${snapshots.size + 1}`; const query = body.query ?? baseQuery
      const rows = body.query?.properties?.[0]?.operator === 'exists' ? [] : allRows
      const snapshot = { id, title: null, entityRevision: 1, question: body.question, query, clarification: null,
        count: rows.length, rows, offset: 0, createdAt: '2026-10-26', scope: { versionIds: [modelRef.versionId], generations: [{ versionId: modelRef.versionId, indexGenerationId: modelRef.indexGenerationId }] },
        options: { models: [modelRef], levels: [{ ...baseQuery.modelLevels[0], name: 'Plan 2', modelTitle: 'Arkitektur' }], objectTypes: ['IfcDoor', 'IfcWall'], propertyPaths: ['Pset_DoorCommon.FireRating'] },
        coverage: { complete: true, files: [{ versionId: modelRef.versionId, status: 'ifc-products' }] } }
      snapshots.set(id, snapshot)
      return route.fulfill({ status: 201, json: { ...snapshot, rows: rows.slice(0, 100) } })
    }
    if (path === root) return route.fulfill({ json: [...snapshots.values()].filter(row => row.title).map(({ id, title }) => ({ id, title })) })
    if (path.startsWith(root + '/')) {
      const [id, part, index] = path.slice(root.length + 1).split('/'); const snapshot = snapshots.get(id)
      if (!snapshot) return route.fulfill({ status: 404 })
      if (part === 'members') return route.fulfill({ json: snapshot.rows.map((row: any) => ref(row.objectId)) })
      if (part === 'objects') return route.fulfill({ json: { ...snapshot.rows[Number(index)], properties: [{ path: 'Pset_DoorCommon.Reference', value: 'D-12' }], relations: [] } })
      if (method === 'PATCH') { const body = route.request().postDataJSON(); snapshot.title = body.title; snapshot.entityRevision++ }
      const offset = Number(url.searchParams.get('offset') ?? 0)
      return route.fulfill({ json: { ...snapshot, rows: snapshot.rows.slice(offset, offset + 100), offset } })
    }
    unexpected.push(`${method} ${path}`); return route.fulfill({ status: 404, json: { detail: 'Oväntat anrop i isolerat prov' } })
  })
  await page.goto('/')
  await expect(page.locator('.wb-viewport-footer')).toContainText('2 objekt', { timeout: 45_000 })
  return { requests, unexpected, errors }
}

test('chatt till hela tabellen och 3D; spara, ladda om, ändra filter utan att skriva över sparat resultat', async ({ page }) => {
  const state = await fixture(page)
  await page.getByLabel('Meddelande', { exact: true }).fill('Visa dörrar på plan 2 som saknar brandklass')
  await page.getByRole('button', { name: 'Granska urval', exact: true }).click()
  const review = page.getByRole('region', { name: 'Objektgranskning', exact: true })
  await expect(review).toContainText('107 objekt i urvalet')
  await expect(page.locator('.wb-viewport-footer')).toContainText('1 av 107 objekt kan markeras')
  await expect(review.getByLabel('Egenskap 1')).toHaveValue('Pset_DoorCommon.FireRating')
  await expect(review.locator('tbody tr')).toHaveCount(100)
  await review.getByRole('button', { name: 'Dörr 0', exact: true }).click()
  await expect(page.locator('.wb-model-selection')).toContainText('Dörr 0')
  await expect(review.getByRole('region', { name: 'Granskat objekts egenskaper' })).toContainText('D-12')
  await review.getByRole('button', { name: 'Stäng egenskaper' }).click()
  await review.getByRole('button', { name: 'Nästa', exact: true }).click()
  await expect(review.locator('tbody tr')).toHaveCount(7)
  await expect(review.getByRole('navigation')).toContainText('101–107 av 107')
  await review.getByLabel('Granskningens namn').fill('Brandklass plan 2')
  await review.getByRole('button', { name: 'Spara granskning', exact: true }).click()
  await expect(review).toContainText('Sparad · Brandklass plan 2')
  await page.reload()
  await page.getByRole('button', { name: 'Sparade granskningar', exact: true }).click()
  await review.getByLabel('Sparade granskningar').selectOption({ label: 'Brandklass plan 2' })
  await expect(review).toContainText('107 objekt i urvalet')
  await expect(page.locator('.wb-viewport-footer')).toContainText('1 av 107 objekt kan markeras')
  await page.screenshot({ path: '/private/tmp/bim-object-review-desktop.png', fullPage: true })
  await review.locator('.review-filters summary').click()
  await review.getByLabel('Villkor 1').selectOption('exists')
  await expect(review).toContainText('ändringar ej tillämpade')
  await expect(review.getByRole('button', { name: 'Spara namn', exact: true })).toBeDisabled()
  await review.getByRole('button', { name: 'Tillämpa filter' }).click()
  await expect(review).toContainText('0 objekt i urvalet')
  await expect(page.locator('.wb-model-selection')).toHaveCount(0)
  await expect(page.locator('.wb-viewport-footer')).toContainText('0 av 0 objekt kan markeras')
  expect(state.requests[1].generations).toEqual({ 'review-v1': 'review-g1' })
  await review.getByLabel('Sparade granskningar').selectOption({ label: 'Brandklass plan 2' })
  await expect(review).toContainText('107 objekt i urvalet')
  await review.getByRole('button', { name: 'Stäng granskning' }).click()
  await expect(page.locator('.wb-viewport-footer')).not.toContainText('kan markeras')
  expect(state.errors).toEqual([]); expect(state.unexpected).toEqual([])
})

test('3D highlights exact generation membership and clears on close', async ({ page }) => {
  await page.route('**/review-harness', route => route.fulfill({ contentType: 'text/html', body: '<html><body></body></html>' }))
  await page.route('**/review-mesh', route => route.fulfill({ json: manifest }))
  await page.goto('/review-harness')
  await page.evaluate(async ({ manifest, modelRef, ref }) => {
    const harness = await import('/tests/e2e/walkHarness.tsx')
    harness.render({ models: [{ id: modelRef.versionId, name: 'Arkitektur', manifest, artifactUrl: '/review-mesh' }], reviewOverlay: { id: 'r1', models: [modelRef], members: [ref, { ...ref, indexGenerationId: 'wrong', objectId: 'context-wall' }] } })
  }, { manifest, modelRef, ref: ref('door-0') })
  await expect(page.locator('.wb-viewport-footer')).toContainText('1 av 2 objekt kan markeras', { timeout: 45_000 })
  const highlights = () => page.evaluate(async () => Object.values((await import('/tests/e2e/walkHarness.tsx')).viewer.scene.objects).filter(object => object.highlighted).map(object => object.id))
  expect(await highlights()).toEqual(['object:review-v1:review-g1:door-0'])
  await page.evaluate(async () => (await import('/tests/e2e/walkHarness.tsx')).render({ reviewOverlay: null }))
  await expect.poll(highlights).toEqual([])
})


test('sparat chattsvar öppnar hela urvalet med svarets frysta generationer', async ({ page }) => {
  const state = await fixture(page, true)
  await page.getByRole('button', { name: 'Granska svarets objekturval', exact: true }).click()
  await expect(page.getByRole('region', { name: 'Objektgranskning', exact: true })).toContainText('107 objekt i urvalet')
  expect(state.requests[0]).toMatchObject({ question: 'Hur många dörrar finns?', versionIds: ['review-v1'], generations: { 'review-v1': 'review-g1' }, query: { objectTypes: ['IfcDoor'] } })
  expect(state.errors).toEqual([]); expect(state.unexpected).toEqual([])
})
