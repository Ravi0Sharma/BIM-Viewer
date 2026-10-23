import { expect, test } from '@playwright/test'

type ModelObject = { id: string; levelId?: string; positions: number[]; indices: number[] }
test.setTimeout(120_000)

function surfacePoint(object: ModelObject) {
  return [0, 1, 2].map(axis => object.indices.slice(0, 3).reduce((sum, vertex) => sum + object.positions[vertex * 3 + axis], 0) / 3)
}

test('modellanteckningar visar linjer, filtreras och öppnar sparat problem', async ({ page, request }) => {
  const errors: string[] = []
  page.on('pageerror', error => errors.push(error.message))
  const created = await request.post('/api/v1/buildings', { data: { name: `Anteckningsprov ${Date.now()}` } })
  expect(created.ok(), await created.text()).toBeTruthy()
  const building = await created.json()
  const seeded = await request.post(`/api/v1/buildings/${building.id}/demo-seed`, { data: {} })
  expect(seeded.ok(), await seeded.text()).toBeTruthy()
  const demo = await seeded.json()
  await expect.poll(async () => (await (await request.get(`/api/v1/buildings/${building.id}/workspace`)).json()).documents[0].currentVersionId).toBe(demo.versionId)
  const workspace = await (await request.get(`/api/v1/buildings/${building.id}/workspace`)).json()
  const document = workspace.documents[0]
  const documentVersion = document.versions.find((item: { id: string }) => item.id === demo.versionId)
  const source = { documentId: document.id, versionId: documentVersion.id, page: 1 }
  const model = workspace.models[0]
  const version = model.versions.find((item: { id: string }) => item.id === model.currentVersionId)
  const artifact = await (await request.get(`/api/v1/model-versions/${version.id}/artifact`)).json()
  const objects = artifact.objects as ModelObject[]
  const placed = [
    { title: 'Kontrollera vägg & anslutning', description: 'Öppen kontroll vid modellens vägg.', status: 'open', object: objects.find(item => item.id === 'demo-wall-1')! },
    { title: 'Avloppsledning kontrollerad', description: 'Kontroll slutförd vid röret.', status: 'resolved', object: objects.find(item => item.id === 'demo-drain-01')! },
  ]
  const issues: { id: string }[] = []
  for (const [index, note] of placed.entries()) {
    expect(note.object).toBeTruthy()
    const response = await request.post(`/api/v1/buildings/${building.id}/issues`, { data: {
      title: note.title, description: note.description, status: note.status, sources: index === 0 ? [source] : [], createRequestId: `model-note-${index}`,
      location: { kind: 'model', modelVersionId: version.id, objectId: note.object.id, point: surfacePoint(note.object), visibleModelVersionIds: [version.id] },
    } })
    expect(response.ok(), await response.text()).toBeTruthy()
    issues.push(await response.json())
  }
  const attachment = await request.post(`/api/v1/issues/${issues[0].id}/attachments`, { multipart: {
    requestId: 'compact-note-image',
    file: { name: 'platskontroll.png', mimeType: 'image/png', buffer: Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aOcQAAAAASUVORK5CYII=', 'base64') },
  } })
  expect(attachment.ok(), await attachment.text()).toBeTruthy()
  const image = await attachment.json()
  const unplaced = await request.post(`/api/v1/buildings/${building.id}/issues`, { data: {
    title: 'Anteckning utan modellplats', status: 'open', location: null, sources: [], createRequestId: 'unplaced-note',
  } })
  expect(unplaced.ok(), await unplaced.text()).toBeTruthy()
  const savedIssues = (await (await request.get(`/api/v1/buildings/${building.id}/workspace`)).json()).issues
  // Synthetic metadata adds a second floor without changing validated IDs or geometry.
  // The drain stays at its real coordinates, so filtering must follow floor identity.
  const upperFloor = { id: 'synthetic-upper-floor', name: 'Syntetiskt övre plan', elevation: 3.2 }
  await page.route(`**/api/v1/model-versions/${version.id}/manifest`, async route => {
    const response = await route.fetch()
    const manifest = await response.json()
    manifest.levels.push(upperFloor)
    manifest.objects.find((item: { id: string }) => item.id === placed[1].object.id).levelId = upperFloor.id
    await route.fulfill({ response, json: manifest })
  })
  await page.route(`**/api/v1/model-versions/${version.id}/artifact`, async route => {
    const response = await route.fetch()
    const data = await response.json()
    data.levels.push(upperFloor)
    data.objects.find((item: { id: string }) => item.id === placed[1].object.id).levelId = upperFloor.id
    await route.fulfill({ response, json: data })
  })
  await page.addInitScript(id => {
    localStorage.setItem('bim.buildingId', id)
    localStorage.setItem('bim.libraryOpen', 'false')
  }, building.id)
  await page.goto('/')
  await expect(page.locator('.wb-model .wb-viewport-footer')).toContainText('10 objekt', { timeout: 45_000 })

  const toggle = page.getByRole('button', { name: 'Anteckningar', exact: true })
  const overview = page.getByRole('region', { name: 'Anteckningsöversikt', exact: true })
  await expect(toggle).toHaveAttribute('aria-pressed', 'false')
  await expect(overview).toHaveCount(0)
  await toggle.click()
  await expect(toggle).toHaveAttribute('aria-pressed', 'true')
  await expect(overview).toBeVisible()
  const notes = page.locator('.wb-model-note')
  await expect(notes).toHaveCount(2)
  const leaders = page.locator('.wb-note-leader')
  await expect(leaders).toHaveCount(2)
  const canvas = page.locator('.wb-model-canvas')
  await expect(page.locator('.wb-model-stage > svg.wb-note-leaders')).toHaveCount(1)
  const layering = await page.locator('.wb-model-stage').evaluate(stage => {
    const lines = stage.querySelector('.wb-note-leaders')!
    const modelCanvas = stage.querySelector('.wb-model-canvas')!
    return { lines: Number(getComputedStyle(lines).zIndex), canvas: Number(getComputedStyle(modelCanvas).zIndex), lineWidth: getComputedStyle(lines.querySelector('path')!).strokeWidth }
  })
  expect(layering.lines).toBeGreaterThan(layering.canvas)
  expect(layering.canvas).toBe(1)
  expect(layering.lineWidth).toBe('1px')
  for (const note of await notes.all()) expect((await note.boundingBox())!.width).toBeLessThanOrEqual(180)
  for (const note of await notes.all()) {
    const card = (await note.boundingBox())!
    const viewport = (await canvas.boundingBox())!
    expect(card.x).toBeGreaterThan(viewport.x + viewport.width / 2)
  }
  await expect(page.locator('.wb-note-leaders .wb-note-thread-start')).toHaveCount(2)
  const pins = page.locator('.wb-model-pin')
  await expect(pins).toHaveCount(2)
  for (const pin of await pins.all()) {
    await expect(pin).toBeVisible()
    await expect(pin).toBeInViewport()
  }
  for (const note of placed) await expect(page.getByRole('button', { name: `Öppna anteckning: ${note.title}`, exact: true })).toBeVisible()
  await expect(overview).not.toContainText('Anteckning utan modellplats')
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBeTruthy()
  await page.screenshot({ path: '/private/tmp/bim-compact-overview.png', fullPage: true })

  const floor = page.getByRole('combobox', { name: 'Modellens våningsplan', exact: true })
  const discipline = page.getByRole('combobox', { name: 'Anteckningar per disciplin', exact: true })
  const status = page.getByRole('combobox', { name: 'Anteckningar per status', exact: true })
  const selectFloor = async (id: string) => {
    const value = await floor.locator('option').evaluateAll((options, id) => options.map(option => (option as HTMLOptionElement).value).find(value => { try { return JSON.parse(value)[2] === id } catch { return false } }), id)
    expect(value).toBeTruthy()
    await floor.selectOption(value!)
  }
  await selectFloor(placed[0].object.levelId!)
  await expect(notes).toHaveCount(1)
  await expect(page.getByRole('button', { name: `Öppna anteckning: ${placed[0].title}`, exact: true })).toBeVisible()
  await selectFloor(upperFloor.id)
  await expect(notes).toHaveCount(1)
  await expect(page.getByRole('button', { name: `Öppna anteckning: ${placed[1].title}`, exact: true })).toBeVisible()
  await floor.selectOption('')
  // The demo has one model discipline; it must remain selectable with both notes.
  await discipline.selectOption(model.discipline)
  await expect(notes).toHaveCount(2)
  await status.selectOption('open')
  await expect(notes).toHaveCount(1)
  await expect(page.getByRole('button', { name: `Öppna anteckning: ${placed[0].title}`, exact: true })).toBeVisible()
  await status.selectOption('resolved')
  await expect(notes).toHaveCount(1)
  await expect(page.getByRole('button', { name: `Öppna anteckning: ${placed[1].title}`, exact: true })).toBeVisible()
  await status.selectOption('in_progress')
  await expect(notes).toHaveCount(0)
  await expect(overview).toContainText('Inga anteckningar matchar urvalet.')
  await page.getByRole('button', { name: 'Visa alla anteckningar', exact: true }).click()
  await expect(floor).toHaveValue('')
  await expect(discipline).toHaveValue('')
  await expect(status).toHaveValue('')
  await expect(notes).toHaveCount(2)

  await toggle.click()
  await expect(overview).toHaveCount(0)
  await expect(notes).toHaveCount(0)
  await toggle.click()
  const first = page.getByRole('button', { name: `Öppna anteckning: ${placed[0].title}`, exact: true })
  await first.focus()
  await first.press('Enter')
  const inspector = page.getByRole('complementary', { name: 'Valt problem', exact: true })
  await expect(inspector).toHaveClass(/issue-comment-card/)
  await expect(inspector.getByRole('heading', { name: placed[0].title, exact: true })).toBeVisible()
  await expect(inspector).toContainText(placed[0].description)
  await expect(first).toHaveCount(0)
  const thread = page.locator('.wb-note-selected-connection')
  await expect(thread).toHaveAttribute('data-note-id', issues[0].id)
  await expect(thread.locator('.wb-note-thread-start')).toHaveAttribute('d', /^M .+ L /)
  await expect.poll(async () => {
    const path = await thread.locator('.wb-note-thread').getAttribute('d')
    const values = path!.match(/-?\d+(?:\.\d+)?/g)!.map(Number)
    const stage = (await page.locator('.wb-model-stage').boundingBox())!
    const card = (await inspector.boundingBox())!
    return Math.abs(values.at(-2)! - (card.x + 24 - stage.x)) < 1 && Math.abs(values.at(-1)! - (card.y + card.height - stage.y)) < 1
  }).toBeTruthy()
  await expect(inspector.locator('.inspector-heading')).toContainText('Kommentar')
  await expect(inspector.locator('.inspector-heading')).toContainText('Öppet')
  const underlay = inspector.locator('.inspector-section').filter({ hasText: 'Underlag' })
  await expect(underlay).toHaveCount(1)
  await expect(underlay.locator('.eyebrow')).toHaveText(/Underlag\s*2/)
  await expect(inspector).not.toContainText('Bilagor')
  const sourceButton = underlay.getByRole('button', { name: `${document.title} · ${documentVersion.revision} · s. 1`, exact: true })
  await expect(sourceButton).toBeVisible()
  const fileLink = underlay.getByRole('link', { name: 'platskontroll.png', exact: true })
  await expect(fileLink).toHaveAttribute('href', `/api/v1/attachments/${image.id}/file`)
  const imageFile = await request.get(`/api/v1/attachments/${image.id}/file`)
  expect(imageFile.ok()).toBeTruthy()
  expect(imageFile.headers()['content-type']).toContain('image/png')
  const inspectorStyle = await inspector.evaluate(element => ({ width: element.getBoundingClientRect().width, radius: parseFloat(getComputedStyle(element).borderRadius), shadow: getComputedStyle(element).boxShadow }))
  expect(inspectorStyle.width).toBeLessThanOrEqual(246)
  expect(inspectorStyle.radius).toBeGreaterThanOrEqual(12)
  expect(inspectorStyle.shadow).not.toBe('none')
  await expect(inspector.getByRole('button', { name: 'Visa sparad plats', exact: true })).toBeVisible()
  await page.screenshot({ path: '/private/tmp/bim-compact-inspector.png', fullPage: true })
  const openedVersion = page.waitForResponse(response => response.url().endsWith(`/document-versions/${source.versionId}/file`))
  await sourceButton.click()
  expect((await openedVersion).ok()).toBeTruthy()
  await expect(page.locator('.wb-pdf canvas')).toBeVisible()
  await expect(page.getByRole('spinbutton', { name: 'Sida', exact: true })).toHaveValue('1')
  await expect(page.locator('.react-pdf__Page__textContent')).toContainText('DEMO - INTE VERKLIGT UNDERLAG')
  await expect(page.getByRole('combobox', { name: 'Aktiv dokumentrevision', exact: true })).toHaveValue(source.versionId)
  await page.getByRole('tab', { name: 'Samordnad modell', exact: true }).click()
  await expect(overview).toBeVisible()
  await inspector.getByRole('button', { name: 'Stäng problem', exact: true }).click()
  await expect(first).toBeVisible()
  await expect(thread).toHaveCount(0)
  const objectToggle = page.getByRole('button', { name: 'Objekt', exact: true })
  const objectPanel = page.locator('.wb-model-objects')
  const expectNotesBesideObjects = async () => {
    await expect(objectPanel).toBeVisible()
    await expect.poll(async () => {
      const panel = (await objectPanel.boundingBox())!
      const viewport = (await canvas.boundingBox())!
      const filters = (await page.locator('.wb-notes-filters').boundingBox())!
      if (panel.y + panel.height > filters.y) return false
      for (const note of await notes.all()) {
        const card = (await note.boundingBox())!
        if (card.x < panel.x + panel.width || card.x + card.width > viewport.x + viewport.width || card.y < viewport.y || card.y + card.height > viewport.y + viewport.height) return false
      }
      return true
    }).toBeTruthy()
    for (const note of await notes.all()) await expect(note).toBeInViewport()
  }
  const beforeObjectsLeft = (await first.boundingBox())!.x
  const beforeObjectsPath = await leaders.first().getAttribute('d')
  await objectToggle.click()
  await expectNotesBesideObjects()
  await expect.poll(() => leaders.first().getAttribute('d')).toBe(beforeObjectsPath)
  await page.screenshot({ path: '/private/tmp/bim-object-notes-desktop.png', fullPage: true })
  // A real pointer click must reach the note while the object browser is open.
  await first.click()
  await expect(inspector.getByRole('heading', { name: placed[0].title, exact: true })).toBeVisible()
  await inspector.getByRole('button', { name: 'Stäng problem', exact: true }).click()
  await objectToggle.click()
  await expect(objectPanel).toHaveCount(0)
  await expect.poll(async () => (await first.boundingBox())!.x).toBe(beforeObjectsLeft)
  await expect.poll(() => leaders.first().getAttribute('d')).toBe(beforeObjectsPath)
  const beforeDrag = await leaders.first().getAttribute('d')
  const box = (await canvas.boundingBox())!
  await page.mouse.move(box.x + box.width * .7, box.y + box.height * .5)
  await page.mouse.down()
  await page.mouse.move(box.x + box.width * .7 + 60, box.y + box.height * .5 + 25, { steps: 8 })
  await page.mouse.up()
  await expect.poll(() => leaders.first().getAttribute('d')).not.toBe(beforeDrag)
  const hide = page.getByRole('button', { name: 'Dölj', exact: true })
  await expect(hide).toBeEnabled()
  await hide.click()
  await expect(notes).toHaveCount(1)
  await expect(first).toHaveCount(0)
  await expect(pins).toHaveCount(1)
  await page.getByRole('button', { name: 'Visa dolda objekt', exact: true }).click()
  await expect(notes).toHaveCount(2)
  await expect(pins).toHaveCount(2)
  await page.setViewportSize({ width: 390, height: 844 })
  await expect(overview).toBeVisible()
  await expect(toggle).toBeVisible()
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBeTruthy()
  await expect(floor).toBeVisible()
  await expect(discipline).toBeVisible()
  await expect(status).toBeVisible()
  await toggle.click()
  await expect(overview).toHaveCount(0)
  await toggle.click()
  await expect(overview).toBeVisible()
  await expect(notes).toHaveCount(2)
  for (const note of await notes.all()) expect((await note.boundingBox())!.width).toBeLessThanOrEqual(180)
  await expect(page.locator('.workspace-app')).toHaveCount(1)
  await first.click()
  await expect(inspector).toBeVisible()
  expect((await inspector.boundingBox())!.width).toBeLessThanOrEqual(220)
  await expect(inspector.getByRole('button', { name: 'Visa sparad plats', exact: true })).toBeVisible()
  await expect(sourceButton).toBeVisible()
  await expect(fileLink).toBeVisible()
  await page.screenshot({ path: '/private/tmp/bim-compact-mobile.png' })
  await inspector.getByRole('button', { name: 'Stäng problem', exact: true }).click()
  await objectToggle.click()
  await expectNotesBesideObjects()
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBeTruthy()
  await page.screenshot({ path: '/private/tmp/bim-object-notes-mobile.png', fullPage: true })
  await first.click()
  await expect(inspector.getByRole('heading', { name: placed[0].title, exact: true })).toBeVisible()
  await inspector.getByRole('button', { name: 'Stäng problem', exact: true }).click()
  await objectToggle.click()
  await expect(objectPanel).toHaveCount(0)
  const finalIssues = (await (await request.get(`/api/v1/buildings/${building.id}/workspace`)).json()).issues
  expect(finalIssues).toEqual(savedIssues)
  expect(errors).toEqual([])
})
