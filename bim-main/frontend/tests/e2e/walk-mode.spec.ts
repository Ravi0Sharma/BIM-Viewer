import { expect, test, type Page } from '@playwright/test'

const floor = { id: 'floor', name: 'Entrégolv', type: 'IfcSlab', levelId: 'level', positions: [-5, 0, -5, -5, 0, 5, 5, 0, 5, 5, 0, -5], indices: [0, 1, 2, 0, 2, 3], color: [.7, .68, .6] }
const wall = { id: 'wall', name: 'Korridorvägg', type: 'IfcWall', levelId: 'level', positions: [-5, 0, -5, 5, 0, -5, 5, 3, -5, -5, 3, -5, -5, 0, -4.6, 5, 0, -4.6, 5, 3, -4.6, -5, 3, -4.6], indices: [0, 2, 1, 0, 3, 2, 4, 5, 6, 4, 6, 7, 3, 7, 6, 3, 6, 2], color: [.3, .15, .1] }
const manifest = { format: 'mesh-json', indexGenerationId: 'walk-g1', levels: [{ id: 'level', name: 'Entréplan', elevation: 400 }], objects: [floor, wall] }
async function harness(page: Page) {
  const errors: string[] = []; page.on('pageerror', error => errors.push(error.message))
  await page.route('**/walk-harness', route => route.fulfill({ contentType: 'text/html', body: `<html><body><script type="module">import R from '/@react-refresh';R.injectIntoGlobalHook(window);window.$RefreshReg$=()=>{};window.$RefreshSig$=()=>t=>t;window.__vite_plugin_react_preamble_installed__=true;</script></body></html>` }))
  await page.route('**/walk-mesh', route => route.fulfill({ json: manifest }))
  await page.goto('/walk-harness')
  await page.evaluate(async data => {
    const h = await import('/tests/e2e/walkHarness.tsx')
    h.render({ models: [{ id: 'walk-v1', name: 'Arkitektur', manifest: data, artifactUrl: '/walk-mesh' }] })
  }, manifest)
  await expect(page.locator('.wb-viewport-footer')).toContainText('2 objekt', { timeout: 45_000 })
  return errors
}
async function state(page: Page) {
  return page.evaluate(async () => {
    const { viewer } = await import('/tests/e2e/walkHarness.tsx')
    const { saveCamera } = await import('/src/workspace/viewports/walk.ts')
    return saveCamera(viewer.camera)
  })
}
async function chooseFloor(page: Page) {
  const canvas = page.locator('.wb-model-canvas'); const b = (await canvas.boundingBox())!
  for (const [x, y] of [[.5, .65], [.5, .5], [.5, .58], [.5, .72], [.5, .9], [.48, .72], [.52, .72], [.6, .65], [.4, .65], [.6, .55]]) {
    // In a short stage the existing floating section dock covers some pixels.
    const available = await page.evaluate(({ x, y }) => document.elementFromPoint(x, y) === document.querySelector('.wb-model-canvas'), { x: b.x + b.width * x, y: b.y + b.height * y })
    if (!available) continue
    await canvas.click({ position: { x: b.width * x, y: b.height * y } })
    if (await page.getByRole('checkbox').isVisible()) { await page.getByRole('checkbox').check(); break }
  }
  await expect(page.getByRole('button', { name: 'Starta här', exact: true })).toBeEnabled()
}
async function place(page: Page) {
  await page.getByRole('button', { name: 'Gå i modellen', exact: true }).click()
  await chooseFloor(page)
  await page.getByRole('button', { name: 'Starta här', exact: true }).click()
  await expect(page.getByRole('toolbar', { name: 'Gångläge', exact: true })).toBeVisible()
}

test('placement stays compact and requires floor confirmation before starting', async ({ page }) => {
  const errors = await harness(page); const initial = await state(page)
  await page.getByRole('button', { name: 'Gå i modellen', exact: true }).click()
  const panel = page.getByRole('region', { name: 'Välj startplats', exact: true })
  await expect(panel.getByText('Klicka på ett golv i modellen.')).toBeVisible()
  await expect(panel.getByRole('button', { name: 'Starta här', exact: true })).toHaveCount(0)
  expect((await panel.boundingBox())!.height).toBeLessThan(150)
  expect(await panel.evaluate(node => getComputedStyle(node).fontFamily)).not.toContain('Tektur')
  await page.screenshot({ path: '/private/tmp/bim-walk-placement-desktop.png' })
  await chooseFloor(page)
  const confirm = panel.getByRole('checkbox')
  await confirm.uncheck()
  await expect(panel.getByRole('button', { name: 'Starta här', exact: true })).toBeDisabled()
  await confirm.check()
  await expect(panel.getByRole('button', { name: 'Starta här', exact: true })).toBeEnabled()
  await expect(panel.getByRole('status')).toContainText('Entrégolv')
  await page.screenshot({ path: '/private/tmp/bim-walk-placement-selected.png' })
  await page.setViewportSize({ width: 390, height: 844 })
  const bounds = (await panel.boundingBox())!
  expect(bounds.x).toBeGreaterThanOrEqual(0); expect(bounds.x + bounds.width).toBeLessThanOrEqual(390)
  await page.screenshot({ path: '/private/tmp/bim-walk-placement-mobile.png' })
  await panel.getByRole('button', { name: 'Avbryt', exact: true }).click()
  await expect(panel).toHaveCount(0)
  expect(await state(page)).toEqual(initial)
  expect(await page.evaluate(async () => (await import('/tests/e2e/walkHarness.tsx')).picked.length)).toBe(0)
  expect(errors).toEqual([])
})

test('W0: plansnapshot restores full state and canvas on success and failure', async ({ page }) => {
  const errors = await harness(page)
  const result = await page.evaluate(async () => {
    const { viewer } = await import('/tests/e2e/walkHarness.tsx')
    const { capturePlan } = await import('/src/workspace/viewports/planImage.ts')
    const { saveCamera } = await import('/src/workspace/viewports/walk.ts')
    const snapshot = () => JSON.stringify({ camera: saveCamera(viewer.camera), backing: [viewer.scene.canvas.canvas.width, viewer.scene.canvas.canvas.height], objects: Object.values(viewer.scene.objects).map(o => [o.id, o.visible]), planes: Object.values(viewer.scene.sectionPlanes).map(p => [p.id, p.active]) })
    viewer.camera.perspective.fov = 53; viewer.camera.ortho.scale = 27
    const before = snapshot(); const ids = Object.keys(viewer.scene.objects).map(id => ({ id, type: id.includes('floor') ? 'IfcSlab' : 'IfcWall' }))
    const image = capturePlan(viewer, ids, [0, 0, 0]); const after = snapshot()
    const original = CanvasRenderingContext2D.prototype.putImageData
    CanvasRenderingContext2D.prototype.putImageData = () => { throw new Error('injected internal snapshot failure') }
    let thrown = false; try { capturePlan(viewer, ids, [0, 0, 0]) } catch { thrown = true } finally { CanvasRenderingContext2D.prototype.putImageData = original }
    const recovered = capturePlan(viewer, ids, [0, 0, 0])
    const withoutWall = capturePlan(viewer, ids.filter(o => !o.id.includes('wall')), [0, 0, 0])
    return { before, after, failed: snapshot(), thrown, image: image.url, recovered: recovered.url, withoutWall: withoutWall.url, bounds: image.bounds }
  })
  expect(result.after).toBe(result.before); expect(result.failed).toBe(result.before); expect(result.thrown).toBe(true)
  expect(result.image).toMatch(/^data:image\/png/); expect(result.bounds[0]).toBeLessThan(-5)
  expect(result.recovered).toBe(result.image); expect(result.withoutWall).not.toBe(result.image)
  expect(errors).toEqual([])
})

test('look drag returning to its start never becomes an issue pick', async ({ page }) => {
  const errors = await harness(page); await place(page)
  const c = (await page.locator('canvas').boundingBox())!; const x = c.width * .75; const y = c.height * .5
  await page.mouse.move(x, y); await page.mouse.down(); await page.mouse.move(x + 60, y); await page.mouse.move(x, y); await page.mouse.up()
  expect(await page.evaluate(async () => (await import('/tests/e2e/walkHarness.tsx')).picked.length)).toBe(0)
  expect(errors).toEqual([])
})

test('walks up and down actual stair triangles without creating issue anchors', async ({ page }) => {
  const errors = await harness(page)
  const positions: number[] = []; const indices: number[] = []
  for (let i = 0; i < 10; i++) {
    const z = 2.5 - i * .3; const y = (i + 1) * .18; const base = positions.length / 3
    positions.push(-1, y, z, 1, y, z, 1, y, z - .3, -1, y, z - .3, -1, y - .18, z, 1, y - .18, z)
    indices.push(base, base + 1, base + 2, base, base + 2, base + 3, base + 4, base + 5, base + 1, base + 4, base + 1, base)
  }
  const stairs = { id: 'stairs', type: 'IfcStairFlight', name: 'Trappa', positions, indices }
  const landing = { ...floor, id: 'landing', name: 'Övre avsats', positions: [-1, 1.8, -.5, 1, 1.8, -.5, 1, 1.8, -2, -1, 1.8, -2] }
  // Match the top-face winding of the flight.
  landing.indices = [0, 1, 2, 0, 2, 3]
  const model = { ...manifest, indexGenerationId: 'stairs-g2', objects: [floor, wall, stairs, landing] }
  await page.route('**/stairs-mesh', route => route.fulfill({ json: model }))
  await page.evaluate(async model => (await import('/tests/e2e/walkHarness.tsx')).render({ models: [{ id: 'stairs-v2', name: 'Trappmodell', manifest: model, artifactUrl: '/stairs-mesh' }] }), model)
  await expect(page.locator('.wb-viewport-footer')).toContainText('4 objekt')
  await page.evaluate(async () => {
    const { viewer } = await import('/tests/e2e/walkHarness.tsx')
    viewer.camera.eye = [0, 6, 5]; viewer.camera.look = [0, 0, 3]
  })
  await place(page)
  await page.evaluate(async () => {
    const { viewer } = await import('/tests/e2e/walkHarness.tsx')
    viewer.camera.eye = [0, 1.65, 3]; viewer.camera.look = [0, 1.65, 2]
  })
  await page.locator('canvas').focus(); await page.keyboard.down('w')
  await expect.poll(async () => (await state(page)).eye[1], { timeout: 15000 }).toBeCloseTo(3.45, 2)
  await page.keyboard.up('w')
  await expect(page.getByLabel('Planöversikt', { exact: true }).getByText('Annan höjd · planen visar startvåningen.')).toBeVisible()
  await page.screenshot({ path: '/private/tmp/bim-walk-stairs.png' })
  await page.keyboard.down('s')
  await expect.poll(async () => (await state(page)).eye[1], { timeout: 15000 }).toBeCloseTo(1.65, 2)
  await page.keyboard.up('s')
  expect(await page.evaluate(async () => (await import('/tests/e2e/walkHarness.tsx')).picked.length)).toBe(0)
  expect(errors).toEqual([])
})

test.describe('real architecture, read only', () => {
  test.skip(process.env.WORKSPACE_WALK_REAL !== '1', 'Requires the local imported DigitalHub/Sixty5 originals')
  for (const project of ['DigitalHub', 'Sixty5']) test(`${project}: real floor, model plan and exact camera recovery`, async ({ page, request }) => {
    test.setTimeout(240_000)
    const errors = await harness(page)
    const buildings = await (await request.get('/api/v1/buildings')).json()
    const building = buildings.find(b => b.name.includes(project))
    expect(building).toBeTruthy()
    const workspace = await (await request.get(`/api/v1/buildings/${building.id}/workspace`)).json()
    const model = workspace.models.find(m => m.discipline === 'A'); const version = model.versions.find(v => v.id === model.currentVersionId)
    // A Sixty5 manifest is >100 MB. Fetch inside the browser like the app;
    // serializing it twice through CDP can terminate Chrome before loading.
    const metadata = await page.evaluate(async version => {
      const metadata = await (await fetch(`/api/v1/model-versions/${version.id}/manifest`)).json();
      (await import('/tests/e2e/walkHarness.tsx')).render({ models: [{ id: version.id, name: 'Arkitektur', manifest: metadata, artifactUrl: `/api/v1/model-versions/${version.id}/artifact` }] })
      return { count: metadata.objects.length, objects: metadata.objects.filter(o => o.type === 'IfcSlab').map(o => ({ id: o.id, type: o.type, levelId: o.levelId })) }
    }, version)
    await expect(page.locator('.wb-viewport-footer')).toContainText(`${metadata.count} objekt`, { timeout: 180_000 })
    const prepared = await page.evaluate(async metadata => {
      const { viewer } = await import('/tests/e2e/walkHarness.tsx')
      const { intersectSurface } = await import('/src/workspace/viewports/picking.ts')
      const slab = metadata.objects.filter(o => o.type === 'IfcSlab').map(object => ({ object, entity: Object.values(viewer.scene.objects).find(e => e.id.endsWith(':' + object.id)) })).find(({ entity }) => entity && entity.aabb[3] - entity.aabb[0] > 4 && entity.aabb[5] - entity.aabb[2] > 4)
      if (!slab) throw new Error('No readable floor slab')
      const bounds = slab.entity.aabb; const geometry = slab.entity.getGeometryData()
      let hit = null
      for (let x = .3; x <= .7 && !hit; x += .2) for (let z = .3; z <= .7 && !hit; z += .2) hit = intersectSurface(geometry.positions, geometry.indices, [bounds[0] + (bounds[3] - bounds[0]) * x, bounds[4] + 1, bounds[2] + (bounds[5] - bounds[2]) * z], [0, -1, 0])
      if (!hit || hit.normal[1] < .9) throw new Error('No upward floor triangle')
      viewer.camera.eye = [hit.point[0] + 2, hit.point[1] + 2, hit.point[2] + 2]; viewer.camera.look = hit.point; viewer.camera.up = [0, 1, 0]
      return { point: hit.point, objectId: slab.object.id, levelId: slab.object.levelId }
    }, metadata)
    // Use the public section tool to remove upper floors above the selected floor.
    await page.getByRole('button', { name: 'Snitt', exact: true }).click()
    await page.evaluate(async point => {
      const { viewer } = await import('/tests/e2e/walkHarness.tsx')
      const bounds = viewer.scene.aabb; const slider = document.querySelector('input[aria-label="Snittposition"]') as HTMLInputElement
      const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value')!.set!
      setter.call(slider, String(Math.max(0, Math.min(1, (point[1] + .3 - bounds[1]) / (bounds[4] - bounds[1])))))
      slider.dispatchEvent(new Event('input', { bubbles: true }))
    }, prepared.point)
    // Position the real floor in the visible part below the placement card.
    await page.getByRole('button', { name: 'Gå i modellen', exact: true }).click()
    const canvas = page.locator('canvas'); const box = (await canvas.boundingBox())!
    await canvas.click({ position: { x: box.width / 2, y: box.height / 2 } })
    await expect(page.getByRole('checkbox')).toBeVisible(); await page.getByRole('checkbox').check()
    await page.getByRole('button', { name: 'Starta här', exact: true }).click()
    await expect(page.getByRole('complementary', { name: 'Planöversikt', exact: true }).locator('img')).toBeVisible()
    await page.screenshot({ path: `/private/tmp/bim-walk-real-${project}.png` })
    const before = await state(page); await canvas.press('w', { delay: 100 }); expect((await state(page)).eye[1]).toBeCloseTo(before.eye[1])
    expect(await page.evaluate(async () => (await import('/tests/e2e/walkHarness.tsx')).picked.length)).toBe(0)
    expect(errors).toEqual([])
  })
})

test('walking places without an issue, stops on lost keyup and restores orbit', async ({ page }) => {
  const errors = await harness(page); const initial = await state(page)
  await place(page)
  await expect(page.getByRole('complementary', { name: 'Planöversikt', exact: true }).locator('img')).toBeVisible()
  const started = await state(page); expect(started.eye[1]).toBeCloseTo(1.65)
  expect(await page.evaluate(async () => { const h = await import('/tests/e2e/walkHarness.tsx'); return [h.picked.length, h.selected.length] })).toEqual([0, 0])
  const canvas = page.locator('.wb-model-canvas'); await canvas.focus(); await page.keyboard.down('w'); await page.waitForTimeout(200)
  const moving = await state(page); expect(moving.eye).not.toEqual(started.eye); expect(moving.eye[1]).toBeCloseTo(1.65)
  await page.getByRole('combobox', { name: 'Gånghastighet', exact: true }).focus(); await page.keyboard.up('w')
  await canvas.focus(); const stopped = await state(page); await page.waitForTimeout(150); expect((await state(page)).eye).toEqual(stopped.eye)
  await page.getByRole('button', { name: 'Ny startplats', exact: true }).click(); await page.keyboard.press('Escape')
  expect((await state(page)).eye).toEqual(stopped.eye)
  await page.getByRole('button', { name: 'Avsluta', exact: true }).click(); expect(await state(page)).toEqual(initial)
  // Re-enabling SDK after a held orbit key must not resurrect it.
  await canvas.focus(); await page.keyboard.down('w'); await page.getByRole('button', { name: 'Gå i modellen', exact: true }).click(); await page.keyboard.up('w')
  await page.keyboard.press('Escape'); await canvas.focus(); const orbit = await state(page); await page.waitForTimeout(150); expect((await state(page)).eye).toEqual(orbit.eye)
  expect(errors).toEqual([])
})

test('inactive mounted viewport pauses walk and ignores held input on return', async ({ page }) => {
  const errors = await harness(page); await place(page)
  await page.locator('canvas').focus(); await page.keyboard.down('w'); await page.waitForTimeout(80)
  await page.evaluate(async () => (await import('/tests/e2e/walkHarness.tsx')).render({ active: false }))
  await page.waitForTimeout(80); const paused = await state(page); await page.keyboard.up('w')
  await page.evaluate(async () => (await import('/tests/e2e/walkHarness.tsx')).render({ active: true }))
  await page.waitForTimeout(100); expect((await state(page)).eye).toEqual(paused.eye)
  await expect(page.getByRole('button', { name: 'Avsluta', exact: true })).toBeVisible()
  expect(errors).toEqual([])
})

test('placement clipping is suspended during walk, restored on exit, and source cameras win', async ({ page }) => {
  const errors = await harness(page)
  await page.getByRole('button', { name: 'Snitt', exact: true }).click()
  await place(page)
  expect(await page.evaluate(async () => Object.values((await import('/tests/e2e/walkHarness.tsx')).viewer.scene.sectionPlanes).every(p => !p.active))).toBe(true)
  await page.getByRole('button', { name: 'Avsluta', exact: true }).click()
  expect(await page.evaluate(async () => Object.values((await import('/tests/e2e/walkHarness.tsx')).viewer.scene.sectionPlanes).every(p => p.active))).toBe(true)
  await place(page)
  await page.evaluate(async () => (await import('/tests/e2e/walkHarness.tsx')).render({ restoreLocation: { kind: 'model', modelVersionId: 'walk-v1', objectId: 'wall', point: [0, 1, -5], camera: { eye: [1, 1.65, 1], look: [0, 1.65, -5], up: [0, 1, 0] } } }))
  await expect(page.getByRole('toolbar', { name: 'Gångläge', exact: true })).toHaveCount(0)
  expect((await state(page)).eye).toEqual([1, 1.65, 1])
  expect(errors).toEqual([])
})

test.describe('touch and layout', () => {
  test.use({ hasTouch: true })
  test('320 px high model keeps placement actions visible and restores a new placement section', async ({ page }) => {
    const errors = await harness(page)
    await page.evaluate(async () => {
      const h = await import('/tests/e2e/walkHarness.tsx'); h.setHeight(320)
      h.viewer.camera.eye = [8, 10, 8]; h.viewer.camera.look = [0, 0, 0]
    })
    await page.getByRole('button', { name: 'Gå i modellen', exact: true }).click()
    await page.getByRole('button', { name: 'Snitt', exact: true }).click()
    await chooseFloor(page)
    const panel = (await page.getByRole('region', { name: 'Välj startplats', exact: true }).boundingBox())!
    expect(panel.y).toBeGreaterThanOrEqual(0); expect(panel.y + panel.height).toBeLessThanOrEqual(320)
    await page.getByRole('button', { name: 'Starta här', exact: true }).click()
    await expect(page.getByRole('complementary', { name: 'Planöversikt', exact: true })).toHaveCount(0)
    await expect(page.getByRole('button', { name: 'Styrspak för gång', exact: true })).toBeVisible()
    await page.getByRole('button', { name: 'Planöversikt', exact: true }).click()
    await expect(page.getByRole('button', { name: 'Styrspak för gång', exact: true })).toBeHidden()
    await page.getByRole('button', { name: 'Avsluta', exact: true }).click()
    expect(await page.evaluate(async () => Object.values((await import('/tests/e2e/walkHarness.tsx')).viewer.scene.sectionPlanes).every(p => p.active))).toBe(true)
    expect(errors).toEqual([])
  })
  test('two fingers walk and look without creating a problem; controls fit three sizes', async ({ page }) => {
    const errors = await harness(page); await place(page)
    for (const [width, height] of [[1512, 982], [960, 800], [390, 844]]) {
      await page.setViewportSize({ width, height })
      const dock = (await page.getByRole('toolbar', { name: 'Gångläge', exact: true }).boundingBox())!
      expect(dock.x).toBeGreaterThanOrEqual(0); expect(dock.x + dock.width).toBeLessThanOrEqual(width)
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width)
      await page.screenshot({ path: `/private/tmp/bim-walk-${width}.png` })
    }
    const stick = (await page.getByRole('button', { name: 'Styrspak för gång', exact: true }).boundingBox())!
    const cdp = await page.context().newCDPSession(page)
    const x = stick.x + stick.width / 2; const y = stick.y + stick.height / 2
    const before = await state(page)
    await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ id: 1, x, y }] })
    await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ id: 1, x, y }, { id: 2, x: 290, y: 480 }] })
    await cdp.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: [{ id: 1, x, y: y - 24 }, { id: 2, x: 325, y: 470 }] })
    await page.waitForTimeout(200)
    const after = await state(page)
    expect(after.eye).not.toEqual(before.eye); expect(after.look).not.toEqual(before.look); expect(after.eye[1]).toBeCloseTo(1.65)
    await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] })
    const stopped = await state(page); await page.waitForTimeout(100); expect((await state(page)).eye).toEqual(stopped.eye)
    expect(await page.evaluate(async () => { const h = await import('/tests/e2e/walkHarness.tsx'); return [h.picked.length, h.selected.length] })).toEqual([0, 0])
    await page.screenshot({ path: '/private/tmp/bim-walk-touch.png' })
    expect(errors).toEqual([])
  })
})
