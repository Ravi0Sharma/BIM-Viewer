import { expect, test } from '@playwright/test'

const floor = { id: 'floor', name: 'Golv', type: 'IfcSlab', positions: [0,0,0, 0,0,4, 4,0,4, 4,0,0], indices: [0,1,2,0,2,3] }
const manifest = { format: 'mesh-json', indexGenerationId: 'priority-g1', objects: [], levels: [{ id: 'level-1', name: 'Plan 1', elevation: 0 }] }
const architecture = { id: 'A', name: 'Arkitektur', manifest, artifactUrl: '/priority-A' }
const plumbing = { id: 'VS', name: 'VS', manifest, artifactUrl: '/priority-VS' }

test('a deselected partial model continues quietly, promotes on demand and reuses its finished geometry', async ({ page }) => {
  const errors: string[] = []
  page.on('pageerror', error => errors.push(error.message))
  await page.route('**/priority-harness', route => route.fulfill({ contentType: 'text/html', body: '<html><body></body></html>' }))
  await page.route('**/priority-A', route => route.fulfill({ json: { format: 'mesh-json', objects: [floor] } }))
  await page.goto('/priority-harness')
  await page.evaluate(async ({ architecture, floor }) => {
    const h = await import('/tests/e2e/walkHarness.tsx')
    const state = { reads: 0, priorities: [] as string[], versions: [] as string[], capture: null as null | (() => { models: { versionId: string }[] }), stream: null as ReadableStreamDefaultController<Uint8Array> | null }
    Object.assign(window, { __priority: state })
    const scheduler = (window as any).scheduler
    Object.defineProperty(window, 'scheduler', { configurable: true, value: { postTask: (run: () => void, options: any) => {
      state.priorities.push(options.priority)
      return scheduler.postTask(run, options)
    } } })
    const fetch = window.fetch.bind(window)
    window.fetch = async (input, init) => {
      if (String(input).endsWith('/priority-VS')) {
        state.reads++
        return new Response(new ReadableStream({ start(controller) {
          state.stream = controller
          controller.enqueue(new TextEncoder().encode('{"format":"mesh-json","objects":[' + JSON.stringify({ ...floor, id: 'vs-0' }) + ','))
        } }))
      }
      return fetch(input, init)
    }
    h.render({ models: [architecture], onLoadedVersionsChange: ids => { state.versions = ids }, onVisualCaptureReady: capture => { state.capture = capture as any } })
  }, { architecture, floor })
  const render = (models: typeof architecture[]) => page.evaluate(async models => (await import('/tests/e2e/walkHarness.tsx')).render({ models }), models)
  const ready = () => expect(page.locator('.wb-model-loading')).toHaveCount(0)
  const active = () => page.evaluate(() => window.__priority.versions)
  await expect.poll(active).toEqual(['A']); await ready()
  const camera = await page.evaluate(async () => Array.from((await import('/tests/e2e/walkHarness.tsx')).viewer.camera.eye))
  await render([architecture, plumbing])
  await expect(page.getByRole('button', { name: 'Avbryt laddning', exact: true })).toBeVisible()
  await expect.poll(() => page.evaluate(() => !!window.__priority.stream)).toBe(true)
  await render([architecture]); await ready()
  await page.evaluate(floor => {
    window.__priority.priorities = []
    const objects = Array.from({ length: 1024 }, (_, i) => JSON.stringify({ ...floor, id: `vs-${i + 1}`, levelId: 'level-1', positions: floor.positions.map((value, axis) => axis % 3 === 0 ? value + 100 : value) }))
    window.__priority.stream!.enqueue(new TextEncoder().encode(objects.join(',') + ','))
  }, floor)
  await expect.poll(() => page.evaluate(() => window.__priority.priorities.includes('background'))).toBe(true)
  expect(await active()).toEqual(['A'])
  expect(await page.evaluate(() => window.__priority.capture!().models.map(model => model.versionId))).toEqual(['A'])
  await page.getByRole('button', { name: 'Visa hela modellen', exact: true }).click()
  expect(await page.evaluate(async () => Array.from((await import('/tests/e2e/walkHarness.tsx')).viewer.camera.eye))).toEqual(camera)
  await page.evaluate(() => { window.__priority.priorities = [] })
  await render([architecture, plumbing])
  await page.evaluate(floor => {
    const objects = Array.from({ length: 1024 }, (_, i) => JSON.stringify({ ...floor, id: `vs-${i + 1025}`, levelId: 'level-1', positions: floor.positions.map((value, axis) => axis % 3 === 0 ? value + 100 : value) }))
    window.__priority.stream!.enqueue(new TextEncoder().encode(objects.join(',') + ']}'))
    window.__priority.stream!.close()
  }, floor)
  await expect.poll(active).toEqual(['A', 'VS']); await ready()
  expect(await page.evaluate(() => window.__priority.reads)).toBe(1)
  expect(await page.evaluate(() => window.__priority.priorities.includes('user-visible'))).toBe(true)
  expect(await page.evaluate(() => window.__priority.capture!().models.map(model => model.versionId))).toEqual(['A', 'VS'])
  const objectIds = await page.evaluate(async () => Object.keys((await import('/tests/e2e/walkHarness.tsx')).viewer.scene.models['model:VS:priority-g1'].objects))
  expect(objectIds).toHaveLength(2049)
  for (let cycle = 0; cycle < 3; cycle++) {
    await render([architecture]); await expect.poll(active).toEqual(['A']); await ready()
    expect(await page.evaluate(async () => {
      const h = await import('/tests/e2e/walkHarness.tsx'); const model = h.viewer.scene.models['model:VS:priority-g1']
      return { hidden: model.culled && !model.visible && !model.pickable && !model.collidable, bounds: Array.from(h.viewer.scene.aabb) }
    })).toEqual({ hidden: true, bounds: [0,0,0,4,0,4] })
    expect(await page.evaluate(() => window.__priority.capture!().models.map(model => model.versionId))).toEqual(['A'])
    await render([architecture, plumbing]); await expect.poll(active).toEqual(['A', 'VS']); await ready()
    expect(await page.evaluate(() => window.__priority.reads)).toBe(1)
    expect(await page.evaluate(async () => Object.keys((await import('/tests/e2e/walkHarness.tsx')).viewer.scene.models['model:VS:priority-g1'].objects))).toEqual(objectIds)
  }
  expect(errors).toEqual([])
})

test('keeps one spare model and releases it after the bounded retention period', async ({ page }) => {
  test.setTimeout(60000)
  const reads = { A: 0, B: 0, C: 0 }
  await page.route('**/cache-harness', route => route.fulfill({ contentType: 'text/html', body: '<html><body></body></html>' }))
  await page.route(/\/cache-[ABC]$/, route => {
    const id = route.request().url().at(-1)! as keyof typeof reads; reads[id]++
    return route.fulfill({ json: { format: 'mesh-json', objects: [floor] } })
  })
  await page.goto('/cache-harness')
  const models = ['A', 'B', 'C'].map(id => ({ id, name: id, manifest, artifactUrl: `/cache-${id}` }))
  const render = async (wanted: typeof models) => {
    await page.evaluate(async models => (await import('/tests/e2e/walkHarness.tsx')).render({ models }), wanted)
    await expect(page.locator('.wb-viewport-footer')).toContainText(`${wanted.length} modeller · ${wanted.length} objekt`)
    await expect(page.locator('.wb-model-loading')).toHaveCount(0)
  }
  const scenes = () => page.evaluate(async () => Object.keys((await import('/tests/e2e/walkHarness.tsx')).viewer.scene.models).sort())
  await render([models[0]])
  await render([models[0], models[1]])
  await render([models[0], models[2]])
  await render([models[0]])
  await expect.poll(scenes).toEqual(['model:A:priority-g1', 'model:C:priority-g1'])
  await expect.poll(scenes, { timeout: 35000 }).toEqual(['model:A:priority-g1'])
  await render([models[0], models[2]])
  expect(reads).toEqual({ A: 1, B: 1, C: 2 })
})

declare global {
  interface Window {
    __priority: { reads: number; priorities: string[]; versions: string[]; capture: null | (() => { models: { versionId: string }[] }); stream: ReadableStreamDefaultController<Uint8Array> | null }
  }
}
