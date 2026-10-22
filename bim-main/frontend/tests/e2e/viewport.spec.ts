import { expect, test, type APIRequestContext, type Page } from '@playwright/test'
import { readFile } from 'node:fs/promises'

// Editing workflows explicitly open the optional library.
test.beforeEach(async ({ page }) => { await page.addInitScript(() => localStorage.setItem('bim.libraryOpen', 'true')) })

test.setTimeout(120_000)
async function openDemo(page: Page, request: APIRequestContext) {
  const response = await request.post('/api/v1/buildings', { data: { name: `Viewport verification ${Date.now()}` } })
  expect(response.ok()).toBeTruthy()
  const building = await response.json()
  const seeded = await request.post(`/api/v1/buildings/${building.id}/demo-seed`, { data: {} })
  expect(seeded.ok()).toBeTruthy()
  await page.addInitScript(id => localStorage.setItem('bim.buildingId', id), building.id)
  await page.goto('/')
  await expect(page.locator('.wb-model .wb-viewport-footer')).toContainText('10 objekt', { timeout: 45_000 })
  const workspace = await (await request.get(`/api/v1/buildings/${building.id}/workspace`)).json()
  return { building, workspace }
}
async function draw(page: Page, x1: number, y1: number, x2: number, y2: number) {
  const box = await page.locator('.wb-pdf .wb-drawing-overlay').boundingBox()
  expect(box).not.toBeNull()
  await page.mouse.move(box!.x + x1, box!.y + y1); await page.mouse.down()
  await page.mouse.move(box!.x + x2, box!.y + y2, { steps: 5 }); await page.mouse.up()
}

test('xeokit renders, picks an exact surface, clips and leaves chat keyboard alone', async ({ page, request }) => {
  const { workspace } = await openDemo(page, request)
  const canvas = page.locator('.wb-model-canvas')
  await expect(canvas).toBeVisible()
  const bounds = await canvas.boundingBox(); expect(bounds).not.toBeNull()
  const pick = async () => {
    for (const [x, y] of [[.54, .55], [.5, .56], [.62, .59], [.46, .6]]) {
      await canvas.click({ position: { x: bounds!.width * x, y: bounds!.height * y } })
      if (await page.locator('.wb-model-selection').isVisible()) return
    }
    throw new Error('No model surface could be selected')
  }
  await pick()
  const id = await page.locator('.wb-model-selection code').innerText()
  const model = workspace.models[0]; const version = model.versions.find((item: { id: string }) => item.id === model.currentVersionId)
  const artifact = await (await request.get(`/api/v1/model-versions/${version.id}/artifact`)).json()
  const object = artifact.objects.find((item: { id: string }) => item.id === id)
  const position = (await page.locator('.wb-model .wb-viewport-footer span').last().innerText()).replace(' m', '').split(' · ').map(Number)
  expect(position).toHaveLength(3)
  for (let axis = 0; axis < 3; axis++) {
    const coordinates = object.positions.filter((_: number, index: number) => index % 3 === axis)
    expect(position[axis]).toBeGreaterThanOrEqual(Math.min(...coordinates) - .012)
    expect(position[axis]).toBeLessThanOrEqual(Math.max(...coordinates) + .012)
  }
  await page.getByRole('button', { name: 'Gå i modellen', exact: true }).click()
  await expect(page.getByRole('region', { name: 'Välj startplats', exact: true })).toBeVisible()
  for (const [x, y] of [[.55, .7], [.55, .8], [.4, .75], [.65, .7]]) {
    await canvas.click({ position: { x: bounds!.width * x, y: bounds!.height * y } })
    if (await page.getByRole('checkbox', { name: 'Jag bekräftar att ytan är ett golv', exact: true }).isVisible()) break
  }
  await page.getByRole('checkbox', { name: 'Jag bekräftar att ytan är ett golv', exact: true }).check()
  await page.getByRole('button', { name: 'Starta här', exact: true }).click()
  await canvas.focus()
  const beforeWalk = await canvas.evaluate(element => element.toDataURL('image/png'))
  await canvas.press('w', { delay: 150 })
  await expect.poll(async () => canvas.evaluate(element => element.toDataURL('image/png'))).not.toBe(beforeWalk)
  const chat = page.getByRole('textbox', { name: 'Meddelande' }); await chat.focus()
  const before = await canvas.screenshot()
  await chat.pressSequentially('wasd')
  expect(await canvas.screenshot()).toEqual(before)
  await expect(chat).toHaveValue('wasd')
  await page.getByRole('button', { name: 'Avsluta', exact: true }).click()
  await page.getByRole('button', { name: 'Snitt', exact: true }).click()
  await expect(page.getByRole('slider', { name: 'Snittposition' })).toBeVisible()
  await page.getByRole('button', { name: 'Dölj', exact: true }).click()
  await expect(page.getByRole('button', { name: 'Visa dolda objekt' })).toBeEnabled()
  await page.getByRole('button', { name: 'Visa dolda objekt' }).click()
  await expect(page.getByRole('button', { name: 'Visa dolda objekt' })).toBeDisabled()
  await expect(page.locator('.wb-viewport-error')).toHaveCount(0)
})

test('PDF annotations persist through undo/redo and calibrated measurements use the server', async ({ page, request }) => {
  const { workspace } = await openDemo(page, request)
  const document = workspace.documents[0]; const versionId = document.currentVersionId
  const annotations = async () => (await request.get(`/api/v1/document-versions/${versionId}/pages/1/annotations`)).json()
  const measurements = async () => (await request.get(`/api/v1/document-versions/${versionId}/pages/1/measurements`)).json()
  await page.getByRole('button', { name: /^Exempelrapport/ }).click()
  await expect(page.locator('.wb-pdf .react-pdf__Page__canvas')).toBeVisible()
  await page.getByRole('button', { name: 'Rektangel', exact: true }).click()
  await draw(page, 100, 120, 200, 220)
  await expect.poll(async () => (await annotations()).length).toBe(1)
  await page.getByRole('button', { name: 'Ångra', exact: true }).click()
  await expect.poll(async () => (await annotations()).length).toBe(0)
  await page.getByRole('button', { name: 'Gör om', exact: true }).click()
  await expect.poll(async () => (await annotations()).length).toBe(1)
  await page.getByRole('button', { name: 'Ångra', exact: true }).click()
  await expect.poll(async () => (await annotations()).length).toBe(0)
  await page.getByRole('button', { name: 'Kalibrera skala', exact: true }).click()
  await draw(page, 100, 120, 200, 120)
  await page.getByRole('spinbutton', { name: 'Känd längd' }).fill('2')
  await page.getByRole('button', { name: 'Kalibrera', exact: true }).click()
  await expect(page.locator('.wb-tool-hint')).toContainText('Skala kalibrerad')
  await page.getByRole('button', { name: 'Mät längd', exact: true }).click()
  await draw(page, 100, 120, 200, 120)
  await page.getByRole('button', { name: 'Spara mått', exact: true }).click()
  await expect.poll(async () => (await measurements()).length).toBe(1)
  expect((await measurements())[0].value).toBeCloseTo(2, 4)
  for (const [tool, expected] of [['Mät area', 4], ['Mät omkrets', 8]] as const) {
    await page.getByRole('button', { name: tool, exact: true }).click()
    const overlay = page.locator('.wb-pdf .wb-drawing-overlay')
    for (const [x, y] of [[100, 120], [200, 120], [200, 220], [100, 220]]) await overlay.click({ position: { x, y } })
    await page.getByRole('button', { name: 'Spara mått', exact: true }).click()
    await expect.poll(async () => (await measurements()).length).toBe(tool === 'Mät area' ? 2 : 3)
    const result = (await measurements()).at(-1)
    expect(result.value).toBeCloseTo(expected, 4)
  }
  await page.getByRole('button', { name: 'Rotera sidan', exact: true }).click()
  await page.getByRole('button', { name: 'Zooma in', exact: true }).click()
  await expect(page.locator('.wb-pdf .wb-drawing-overlay text').filter({ hasText: '2.00 m' })).toBeVisible()
  await expect(page.locator('.wb-viewport-error')).toHaveCount(0)
})

test('a model location keeps its original camera and PNG when the camera moves before saving', async ({ page, request }) => {
  await page.addInitScript(() => {
    const NativeFile = window.File
    const captures: File[] = []
    Object.assign(window, { __viewportCaptures: captures })
    window.File = class extends NativeFile {
      constructor(bits: BlobPart[], name: string, options?: FilePropertyBag) {
        super(bits, name, options)
        if (name.startsWith('platsbild-')) captures.push(this)
      }
    }
  })
  const { building } = await openDemo(page, request)
  const canvas = page.locator('.wb-model-canvas'); const box = (await canvas.boundingBox())!
  for (const [x, y] of [[.54, .55], [.5, .56], [.62, .59], [.46, .6]]) {
    await canvas.click({ position: { x: box.width * x, y: box.height * y } })
    if (await page.locator('.wb-model-selection').isVisible()) break
  }
  await expect(page.locator('.wb-model-selection')).toBeVisible()
  const captured = await page.evaluate(async () => {
    const files = (window as unknown as { __viewportCaptures: File[] }).__viewportCaptures
    return { name: files.at(-1)!.name, count: files.length }
  })
  const originalBytes = await page.evaluate(async () => Array.from(new Uint8Array(await (window as unknown as { __viewportCaptures: File[] }).__viewportCaptures.at(-1)!.arrayBuffer())))
  expect(originalBytes.length).toBeGreaterThan(1000)
  const originalFrame = await canvas.evaluate(element => element.toDataURL('image/png'))
  await page.getByRole('button', { name: 'Nytt problem', exact: true }).click()
  const editor = page.getByRole('complementary', { name: 'Nytt problem' })
  await expect(editor.locator('.pending-file')).toHaveText(captured.name)
  await editor.getByLabel('Rubrik', { exact: true }).fill('Fryst modellplats')
  await page.mouse.move(box.x + box.width * .4, box.y + box.height * .4); await page.mouse.down()
  await page.mouse.move(box.x + box.width * .4 + 85, box.y + box.height * .4 + 25, { steps: 8 }); await page.mouse.up()
  await expect.poll(async () => canvas.evaluate(element => element.toDataURL('image/png'))).not.toBe(originalFrame)
  expect(await page.evaluate(() => (window as unknown as { __viewportCaptures: File[] }).__viewportCaptures.length)).toBe(captured.count)
  await editor.getByRole('button', { name: 'Spara problem', exact: true }).click()
  const inspector = page.getByRole('complementary', { name: 'Valt problem' })
  await expect(inspector.getByRole('heading', { name: 'Fryst modellplats' })).toBeVisible()
  const workspace = await (await request.get(`/api/v1/buildings/${building.id}/workspace`)).json()
  const issue = workspace.issues.find((item: { title: string }) => item.title === 'Fryst modellplats')
  expect(issue.location.camera.eye).toHaveLength(3)
  expect(issue.attachments).toHaveLength(1)
  const image = await request.get(`/api/v1/attachments/${issue.attachments[0].id}/file`)
  expect(Array.from(await image.body())).toEqual(originalBytes)
  const decoded = await page.evaluate(async bytes => {
    const bitmap = await createImageBitmap(new Blob([new Uint8Array(bytes)], { type: 'image/png' }))
    return { width: bitmap.width, height: bitmap.height }
  }, originalBytes)
  expect(decoded.width).toBeGreaterThan(400); expect(decoded.height).toBeGreaterThan(300)
  await inspector.getByRole('button', { name: 'Visa sparad plats', exact: true }).click()
  // Replaying the stored camera reconstructs the frozen view. Compare decoded
  // pixels, avoiding PNG compressor differences and the outer focus border.
  await expect.poll(async () => page.evaluate(async bytes => {
    const element = document.querySelector('.wb-model-canvas') as HTMLCanvasElement
    const reference = await createImageBitmap(new Blob([new Uint8Array(bytes)], { type: 'image/png' }))
    const current = await createImageBitmap(await (await fetch(element.toDataURL('image/png'))).blob())
    const read = (image: ImageBitmap) => { const canvas = document.createElement('canvas'); canvas.width = reference.width; canvas.height = reference.height; const context = canvas.getContext('2d')!; context.drawImage(image, 0, 0, reference.width, reference.height); return context.getImageData(0, 0, reference.width, reference.height).data }
    const a = read(reference); const b = read(current); let difference = 0; let count = 0
    for (let y = 10; y < reference.height - 10; y++) for (let x = 10; x < reference.width - 10; x++) for (let c = 0; c < 4; c++) { const index = (y * reference.width + x) * 4 + c; difference += Math.abs(a[index] - b[index]); count++ }
    return difference / count
  }, originalBytes)).toBeLessThan(2)
})

test('revision overlay saves manual transforms and reference-point alignment and reopens them', async ({ page, request }) => {
  const { workspace } = await openDemo(page, request)
  const document = workspace.documents[0]; const baseId = document.currentVersionId
  const bytes = await readFile(new URL('./fixtures/plan-B.pdf', import.meta.url))
  const upload = await request.post(`/api/v1/documents/${document.id}/versions`, { multipart: { file: { name: 'overlay-B.pdf', mimeType: 'application/pdf', buffer: bytes }, revision: 'B' } })
  expect(upload.ok(), await upload.text()).toBeTruthy(); const overlayId = (await upload.json()).versionId
  await expect.poll(async () => (await (await request.get(`/api/v1/buildings/${workspace.building.id}/workspace`)).json()).documents[0].currentVersionId).toBe(overlayId)
  await page.reload()
  const open = async () => {
    await page.getByRole('complementary', { name: 'Projektbibliotek' }).getByRole('button', { name: /^Exempelrapport/ }).click()
    await page.getByRole('button', { name: 'Jämför', exact: true }).click()
    const dialog = page.getByRole('dialog'); await dialog.getByLabel('Basrevision').selectOption(baseId); await dialog.getByLabel('Överlagring').selectOption(overlayId)
    await dialog.getByRole('button', { name: 'Öppna jämförelse', exact: true }).click()
    await expect(page.locator('.wb-compare .react-pdf__Page__canvas')).toHaveCount(2)
  }
  const saved = async () => (await (await request.get(`/api/v1/revision-alignments?baseVersionId=${baseId}&overlayVersionId=${overlayId}`)).json())[0]
  await open()
  await page.getByRole('spinbutton', { name: 'Förskjutning X', exact: true }).fill('-25')
  await page.getByRole('spinbutton', { name: 'Förskjutning Y', exact: true }).fill('40')
  await page.getByRole('spinbutton', { name: 'Rotation grader', exact: true }).fill('5')
  await page.getByRole('spinbutton', { name: 'Skala', exact: true }).fill('1.1')
  await page.getByRole('slider', { name: 'Transparens', exact: true }).focus(); await page.keyboard.press('End'); await page.keyboard.press('ArrowLeft')
  await page.getByRole('button', { name: 'Spara inpassning', exact: true }).click()
  await expect.poll(async () => (await saved())?.transform.translation[0]).toBe(-25)
  expect((await saved()).transform.rotation).toBeCloseTo(Math.PI / 36, 6)
  expect((await saved()).transform.scale).toBeCloseTo(1.1, 6)
  await page.locator('.workspace-tab.active .tab-close').click()
  await open()
  await expect(page.getByRole('spinbutton', { name: 'Förskjutning X', exact: true })).toHaveValue('-25')
  await expect(page.getByRole('spinbutton', { name: 'Förskjutning Y', exact: true })).toHaveValue('40')
  await page.getByRole('button', { name: 'Referenspunkter', exact: true }).click()
  const base = page.locator('.wb-compare-layer.base .wb-drawing-overlay'); const overlay = page.locator('.wb-compare-layer.overlay .wb-drawing-overlay')
  await base.click({ position: { x: 100, y: 100 } }); await base.click({ position: { x: 200, y: 100 } })
  await overlay.click({ position: { x: 120, y: 120 } }); await overlay.click({ position: { x: 220, y: 120 } })
  await page.getByRole('button', { name: 'Passa in', exact: true }).click()
  await page.getByRole('button', { name: 'Spara inpassning', exact: true }).click()
  await expect.poll(async () => (await saved())?.entityRevision).toBe(2)
  expect((await saved()).transform.translation[0]).toBeCloseTo(-25, 5)
  expect((await saved()).transform.translation[1]).toBeCloseTo(-25, 5)
  expect((await saved()).transform.scale).toBeCloseTo(1, 5)
  expect((await saved()).transform.rotation).toBeCloseTo(0, 5)
  await page.locator('.workspace-tab.active .tab-close').click()
  await open()
  await expect(page.getByRole('spinbutton', { name: 'Förskjutning X', exact: true })).toHaveValue('-25')
  await expect(page.locator('.wb-viewport-error')).toHaveCount(0)
})
