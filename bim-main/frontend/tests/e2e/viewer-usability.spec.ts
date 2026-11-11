import { expect, test, type Page } from '@playwright/test'

const floor = { id: 'floor', globalId: 'GUID-FLOOR', name: 'Entrégolv', type: 'IfcSlab', levelId: 'level', positions: [-5, 0, -5, -5, 0, 5, 5, 0, 5, 5, 0, -5], indices: [0, 1, 2, 0, 2, 3], color: [.7, .68, .6] }
const wall = { id: 'wall', globalId: 'GUID-WALL', name: 'Korridorvägg', type: 'IfcWall', levelId: 'level', positions: [-5, 0, -5, 5, 0, -5, 5, 3, -5, -5, 3, -5], indices: [0, 2, 1, 0, 3, 2], color: [.3, .15, .1] }
const manifest = { format: 'mesh-json', indexGenerationId: 'usability-g1', levels: [{ id: 'level', name: 'Entréplan', elevation: 0 }], objects: [floor, wall] }
const model = { id: 'usability-v1', name: 'Arkitektur', manifest, artifactUrl: '/usability-mesh' }
const preamble = `<html><body><script type="module">import R from '/@react-refresh';R.injectIntoGlobalHook(window);window.$RefreshReg$=()=>{};window.$RefreshSig$=()=>t=>t;window.__vite_plugin_react_preamble_installed__=true;</script></body></html>`

async function harness(page: Page, objects = manifest.objects) {
  const errors: string[] = []
  page.on('pageerror', error => errors.push(error.message))
  const data = { ...manifest, objects }
  await page.route('**/usability-harness', route => route.fulfill({ contentType: 'text/html', body: preamble }))
  await page.route('**/usability-mesh', route => route.fulfill({ json: data }))
  await page.goto('/usability-harness')
  await page.evaluate(async data => {
    const h = await import('/tests/e2e/walkHarness.tsx')
    h.render({ models: [{ id: 'usability-v1', name: 'Arkitektur', manifest: data, artifactUrl: '/usability-mesh' }] })
  }, data)
  await expect(page.locator('.wb-viewport-footer')).toContainText(`${objects.length} objekt`, { timeout: 45_000 })
  await expect(page.locator('.wb-model-loading')).toHaveCount(0)
  return errors
}

async function camera(page: Page) {
  return page.evaluate(async () => {
    const { viewer } = await import('/tests/e2e/walkHarness.tsx')
    const { saveCamera } = await import('/src/workspace/viewports/walk.ts')
    return saveCamera(viewer.camera)
  })
}

test('adding and removing a discipline preserves camera, floor selection and clipping', async ({ page }) => {
  const errors = await harness(page)
  const selector = page.getByRole('combobox', { name: 'Modellens våningsplan', exact: true })
  await selector.selectOption({ label: 'Entréplan · Arkitektur' })
  const chosenLevel = await selector.inputValue()
  await page.getByRole('button', { name: 'Snitt', exact: true }).click()
  await page.evaluate(async () => {
    const { viewer } = await import('/tests/e2e/walkHarness.tsx')
    viewer.camera.eye = [8, 4, 3]; viewer.camera.look = [1, 1, 0]; viewer.camera.up = [0, 1, 0]
    viewer.camera.perspective.fov = 47
  })
  const before = await camera(page)
  const extraManifest = { ...manifest, indexGenerationId: 'usability-mep-g1', levels: [{ id: 'mep-level', name: 'Entréplan', elevation: 0 }], objects: [{ ...floor, id: 'mep-floor', levelId: 'mep-level' }] }
  const extra = { id: 'usability-mep-v1', name: 'Ventilation', manifest: extraManifest, artifactUrl: '/usability-mep-mesh' }
  await page.route('**/usability-mep-mesh', route => route.fulfill({ json: extraManifest }))
  await page.evaluate(async models => (await import('/tests/e2e/walkHarness.tsx')).render({ models }), [model, extra])
  await expect(page.locator('.wb-viewport-footer')).toContainText('2 modeller · 3 objekt')
  await expect(page.locator('.wb-model-loading')).toHaveCount(0)
  expect(await camera(page)).toEqual(before)
  await expect(selector).toHaveValue(chosenLevel)
  await expect(page.getByRole('button', { name: 'Snitt', exact: true })).toHaveAttribute('aria-pressed', 'true')
  // Identical names/heights do not silently merge separate model floors.
  expect(await page.evaluate(async () => Object.values((await import('/tests/e2e/walkHarness.tsx')).viewer.scene.objects).find(object => object.id.endsWith(':mep-floor'))?.visible)).toBe(false)
  await page.evaluate(async model => (await import('/tests/e2e/walkHarness.tsx')).render({ models: [model] }), model)
  await expect(page.locator('.wb-viewport-footer')).toContainText('1 modeller · 2 objekt')
  expect(await camera(page)).toEqual(before)
  await expect(selector).toHaveValue(chosenLevel)
  expect(errors).toEqual([])
})

test('object pagination reaches beyond 150 and GUID search exposes every property group', async ({ page }) => {
  const objects = Array.from({ length: 161 }, (_, index) => ({ ...floor, id: `object-${index + 1}`, globalId: `GUID-OBJECT-${index + 1}`, name: `Objekt ${index + 1}`, properties: { Grupp1: { a: 1 }, Grupp2: { b: 2 }, Grupp3: { c: 3 }, Grupp4: { d: 4 }, Grupp5: { Kontroll: 'Sista egenskapen' } } }))
  const errors = await harness(page, objects)
  await page.getByRole('button', { name: 'Objekt', exact: true }).click()
  const browser = page.getByRole('complementary', { name: 'Modellobjekt', exact: true })
  await expect(browser.getByRole('status')).toContainText('161 av 161 objekt')
  await expect(browser.locator('.wb-object-results button')).toHaveCount(100)
  await browser.getByRole('button', { name: 'Nästa objektsida', exact: true }).click()
  await expect(browser.locator('.wb-object-results button')).toHaveCount(61)
  await expect(browser.getByRole('status')).toContainText('Visar 101–161')
  await expect(browser.getByRole('button', { name: 'Nästa objektsida', exact: true })).toBeDisabled()
  await browser.getByRole('searchbox', { name: 'Sök modellobjekt', exact: true }).fill('GUID-OBJECT-161')
  await expect(browser.getByRole('status')).toContainText('1 av 161 objekt')
  await browser.locator('.wb-object-results button').click()
  const selection = page.locator('.wb-model-selection')
  await expect(selection).toContainText('Objekt 161')
  await expect(selection.locator('details')).toHaveCount(5)
  await selection.getByText('Grupp5', { exact: true }).click()
  await expect(selection.getByText(/Sista egenskapen/)).toBeVisible()
  await browser.getByRole('searchbox', { name: 'Sök modellobjekt', exact: true }).fill('finns-inte')
  await expect(browser).toContainText('Inga objekt matchar sökningen.')
  expect(errors).toEqual([])
})

test('one model floor selector serves notes, and model plan opens without entering walk mode', async ({ page }) => {
  const errors = await harness(page)
  await page.getByRole('button', { name: 'Anteckningar', exact: true }).click()
  await expect(page.getByRole('combobox', { name: 'Modellens våningsplan', exact: true })).toHaveCount(1)
  await expect(page.getByRole('combobox', { name: 'Anteckningar per våningsplan', exact: true })).toHaveCount(0)
  await page.getByRole('combobox', { name: 'Modellens våningsplan', exact: true }).selectOption({ label: 'Entréplan · Arkitektur' })
  await expect(page.locator('.wb-notes-filters')).toContainText('Modellvåning: Entréplan · Arkitektur')
  await page.getByRole('button', { name: 'Anteckningar', exact: true }).click()
  const before = await camera(page)
  await page.getByRole('button', { name: 'Modellplan', exact: true }).click()
  await expect(page.getByRole('complementary', { name: 'Planöversikt', exact: true }).locator('img')).toBeVisible()
  await expect(page.getByRole('toolbar', { name: 'Gångläge', exact: true })).toHaveCount(0)
  await expect(page.getByRole('region', { name: 'Välj startplats', exact: true })).toHaveCount(0)
  expect(await camera(page)).toEqual(before)
  expect(await page.evaluate(async () => (await import('/tests/e2e/walkHarness.tsx')).picked.length)).toBe(0)
  expect(errors).toEqual([])
})

test('fullscreen includes model tools and has a visible exit control', async ({ page }) => {
  const errors = await harness(page)
  await page.getByRole('button', { name: 'Helskärm', exact: true }).click()
  await expect(page.getByRole('button', { name: 'Lämna helskärm', exact: true })).toBeVisible()
  expect(await page.evaluate(() => document.fullscreenElement?.contains(document.querySelector('[aria-label="Modellverktyg"]')))).toBe(true)
  await expect(page.getByRole('toolbar', { name: 'Modellverktyg', exact: true })).toBeVisible()
  await expect(page.getByRole('combobox', { name: 'Modellens våningsplan', exact: true })).toBeVisible()
  await page.getByRole('button', { name: 'Lämna helskärm', exact: true }).click()
  await expect.poll(() => page.evaluate(() => document.fullscreenElement === null)).toBe(true)
  await expect(page.getByRole('button', { name: 'Helskärm', exact: true })).toBeVisible()
  expect(errors).toEqual([])
})

test('explicit shared floors affect both models and removing a member stays removed after All', async ({ page }) => {
  const errors = await harness(page)
  const extraManifest = { ...manifest, indexGenerationId: 'usability-mep-g1', levels: [{ id: 'mep-level', name: 'Entréplan', elevation: 0 }], objects: [{ ...floor, id: 'mep-floor', levelId: 'mep-level' }] }
  const extra = { id: 'usability-mep-v1', name: 'Ventilation', manifest: extraManifest, artifactUrl: '/usability-mep-mesh' }
  await page.route('**/usability-mep-mesh', route => route.fulfill({ json: extraManifest }))
  await page.evaluate(async models => (await import('/tests/e2e/walkHarness.tsx')).render({ models }), [model, extra])
  await expect(page.locator('.wb-viewport-footer')).toContainText('2 modeller · 3 objekt')
  const visibility = () => page.evaluate(async () => {
    const objects = Object.values((await import('/tests/e2e/walkHarness.tsx')).viewer.scene.objects)
    return { architecture: objects.find(object => object.id.endsWith(':floor'))?.visible, ventilation: objects.find(object => object.id.endsWith(':mep-floor'))?.visible }
  })
  const selector = page.getByRole('combobox', { name: 'Modellens våningsplan', exact: true })
  await selector.selectOption({ label: 'Entréplan · Arkitektur' })
  await expect.poll(visibility).toEqual({ architecture: true, ventilation: false })
  await page.locator('.wb-level-group summary').click()
  const ventilation = page.getByRole('checkbox', { name: 'Entréplan · Ventilation', exact: true })
  await ventilation.check()
  await expect.poll(visibility).toEqual({ architecture: true, ventilation: true })
  await expect(page.locator('.wb-level-group summary')).toContainText('2 modellplan')
  await ventilation.uncheck()
  await expect.poll(visibility).toEqual({ architecture: true, ventilation: false })
  await selector.selectOption('')
  await expect.poll(visibility).toEqual({ architecture: true, ventilation: true })
  await selector.selectOption({ label: 'Entréplan · Arkitektur' })
  await expect.poll(visibility).toEqual({ architecture: true, ventilation: false })
  await expect(page.locator('.wb-level-group summary')).toContainText('1 modellplan')
  await page.getByRole('button', { name: 'Visa hela modellen', exact: true }).click()
  await expect(selector).toHaveValue('')
  await expect.poll(visibility).toEqual({ architecture: true, ventilation: true })
  expect(errors).toEqual([])
})

test('model plan keyboard selection rejects empty space and starts walking only after confirmation', async ({ page }) => {
  const errors = await harness(page)
  await page.getByRole('button', { name: 'Modellplan', exact: true }).click()
  const plan = page.getByRole('complementary', { name: 'Planöversikt', exact: true })
  await expect(plan.locator('img')).toBeVisible()
  await page.screenshot({ path: '/private/tmp/bim-viewer-final.png' })
  const target = plan.getByRole('button', { name: /^Välj plats i modellplanen/ })
  await target.focus()
  for (let i = 0; i < 10; i++) { await target.press('ArrowLeft'); await target.press('ArrowUp') }
  await target.press('Enter')
  await expect(plan.getByRole('status')).toContainText('Ingen giltig golvyta här.')
  await expect(page.getByRole('toolbar', { name: 'Gångläge', exact: true })).toHaveCount(0)
  for (let i = 0; i < 10; i++) { await target.press('ArrowRight'); await target.press('ArrowDown') }
  await target.press('Enter')
  const placement = page.getByRole('region', { name: 'Välj startplats', exact: true })
  await expect(placement).toBeVisible()
  await expect(placement.getByRole('status')).toContainText('Entrégolv')
  await expect(placement.getByRole('button', { name: 'Starta här', exact: true })).toBeDisabled()
  await placement.getByRole('checkbox', { name: 'Jag bekräftar att ytan är ett golv', exact: true }).check()
  await placement.getByRole('button', { name: 'Starta här', exact: true }).click()
  await expect(page.getByRole('toolbar', { name: 'Gångläge', exact: true })).toBeVisible()
  expect((await camera(page)).eye[1]).toBeCloseTo(1.65)
  expect(await page.evaluate(async () => { const h = await import('/tests/e2e/walkHarness.tsx'); return [h.picked.length, h.selected.length] })).toEqual([0, 0])
  expect(errors).toEqual([])
})

for (const objects of [[floor, wall], [floor]]) {
  test(`isolation toggles back to the whole building with ${objects.length} objects`, async ({ page }) => {
    const errors = await harness(page, objects)
    await page.getByRole('button', { name: 'Objekt', exact: true }).click()
    const selectFloor = () => page.locator('.wb-object-results button').filter({ hasText: 'Entrégolv' }).click()
    const visibleCount = () => page.evaluate(async () => Object.values((await import('/tests/e2e/walkHarness.tsx')).viewer.scene.objects).filter(object => object.visible).length)
    await selectFloor()
    const isolate = page.getByRole('button', { name: 'Isolera objekt', exact: true })
    await isolate.click()
    const restore = page.getByRole('button', { name: 'Visa hela byggnaden', exact: true })
    await expect(restore).toBeVisible()
    await expect.poll(visibleCount).toBe(1)
    // Selecting the same object again must keep the return action.
    await selectFloor()
    await expect(restore).toBeVisible()
    await page.getByRole('combobox', { name: 'Modellens våningsplan', exact: true }).selectOption({ label: 'Entréplan · Arkitektur' })
    await page.getByRole('button', { name: 'Snitt', exact: true }).click()
    await page.evaluate(async () => {
      const { viewer } = await import('/tests/e2e/walkHarness.tsx')
      viewer.cameraFlight.cancel()
      viewer.camera.eye = [8, 4, 3]; viewer.camera.look = [1, 1, 0]; viewer.camera.up = [0, 1, 0]
      viewer.camera.projection = 'ortho'; viewer.camera.ortho.scale = 7
    })
    const beforeRestore = await camera(page)
    await restore.click()
    await expect.poll(visibleCount).toBe(objects.length)
    expect(await camera(page)).toEqual(beforeRestore)
    await expect(page.getByRole('combobox', { name: 'Modellens våningsplan', exact: true })).toHaveValue('')
    await expect(page.getByRole('button', { name: 'Snitt', exact: true })).toHaveAttribute('aria-pressed', 'false')
    await selectFloor()
    await expect(isolate).toBeVisible()
    if (objects.length > 1) {
      await isolate.click()
      await page.getByRole('button', { name: 'Visa dolda objekt', exact: true }).click()
      await expect(isolate).toBeVisible()
      await expect.poll(visibleCount).toBe(objects.length)
    }
    expect(errors).toEqual([])
  })
}
