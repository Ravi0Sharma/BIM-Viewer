import { expect, test } from '@playwright/test'

const floor = { id: 'floor', name: 'Golv', type: 'IfcSlab', positions: [6580201.125, 3.123456789, 162601.25, 6580201.125, 3.123456789, 162605.25, 6580205.125, 3.123456789, 162605.25, 6580205.125, 3.123456789, 162601.25], indices: [0, 1, 2, 0, 2, 3] }
const manifest = { format: 'mesh-json', indexGenerationId: 'loading-g1', objects: [floor] }
const original = { id: 'original', name: 'Arkitektur', manifest, artifactUrl: '/loading-original' }
const replacement = { id: 'replacement', name: 'Ventilation', manifest, artifactUrl: '/loading-replacement' }

test('first-load and update errors differ; retry keeps the working scene until commit', async ({ page }) => {
  let failOriginal = true, failReplacement = true
  await page.route('**/loading-harness', route => route.fulfill({ contentType: 'text/html', body: '<html><body></body></html>' }))
  await page.route('**/loading-original', route => failOriginal ? route.fulfill({ status: 503 }) : route.fulfill({ json: manifest }))
  await page.route('**/loading-replacement', route => failReplacement ? route.fulfill({ status: 503 }) : route.fulfill({ json: manifest }))
  await page.goto('/loading-harness')
  await page.evaluate(async model => (await import('/tests/e2e/walkHarness.tsx')).render({ models: [model] }), original)
  await expect(page.getByRole('alert')).toContainText('Första laddningen misslyckades. Ingen modellvy är tillgänglig.')
  await expect(page.getByRole('alert')).not.toContainText('Föregående')
  failOriginal = false
  await page.getByRole('button', { name: 'Försök igen', exact: true }).click()
  await expect(page.locator('.wb-viewport-footer')).toContainText('Arkitektur')
  await page.evaluate(async model => (await import('/tests/e2e/walkHarness.tsx')).render({ models: [model] }), replacement)
  await expect(page.getByRole('alert')).toContainText('Uppdateringen misslyckades. Föregående fungerande vy behålls.')
  const oldVisible = () => page.evaluate(async () => {
    const scene = (await import('/tests/e2e/walkHarness.tsx')).viewer.scene
    return !!scene.models['model:original:loading-g1'] && !scene.models['model:original:loading-g1'].culled
  })
  expect(await oldVisible()).toBe(true)
  await page.getByRole('button', { name: 'Försök igen', exact: true }).click()
  await expect(page.getByRole('alert')).toContainText('Uppdateringen misslyckades')
  expect(await oldVisible()).toBe(true)
  failReplacement = false
  await page.getByRole('button', { name: 'Försök igen', exact: true }).click()
  await expect(page.locator('.wb-viewport-footer')).toContainText('Ventilation')
  await expect(page.getByRole('alert')).toHaveCount(0)
})

test('partial loads cancel, reuse their generation and release each scene exactly once across restart', async ({ page }) => {
  const errors: string[] = []
  page.on('pageerror', error => errors.push(error.message))
  page.on('console', message => { if (message.type() === 'error' && /\[ERROR\]|already exists|duplicate/i.test(message.text())) errors.push(message.text()) })
  await page.route('**/loading-harness', route => route.fulfill({ contentType: 'text/html', body: '<html><body></body></html>' }))
  await page.route('**/loading-original', route => route.fulfill({ json: manifest }))
  await page.route('**/loading-replacement', route => route.fulfill({ json: manifest }))
  await page.goto('/loading-harness')
  await page.evaluate(async model => (await import('/tests/e2e/walkHarness.tsx')).render({ models: [model] }), original)
  await expect(page.locator('.wb-viewport-footer')).toContainText('1 modeller · 1 objekt')
  await expect(page.locator('.wb-model-loading')).toHaveCount(0)

  await page.evaluate(async object => {
    const h = await import('/tests/e2e/walkHarness.tsx')
    const models = Object.values(h.viewer.scene.models)
    const prototype = Object.getPrototypeOf(models[0]); const destroy = prototype.destroy
    const state = { full: false, cancellations: 0, destroyed: new Map<object, number>() }
    prototype.destroy = function () { state.destroyed.set(this, (state.destroyed.get(this) ?? 0) + 1); return destroy.call(this) }
    const fetch = window.fetch.bind(window)
    window.fetch = async (input, init) => {
      if (!state.full && String(input).endsWith('/loading-replacement')) return new Response(new ReadableStream({
        start(controller) { controller.enqueue(new TextEncoder().encode('{"format":"mesh-json","objects":[' + JSON.stringify(object) + ',')) },
        cancel() { state.cancellations++ },
      }))
      return fetch(input, init)
    }
    Object.assign(window, { __loadingState: state })
  }, floor)

  const sceneModels = () => page.evaluate(async () => Object.keys((await import('/tests/e2e/walkHarness.tsx')).viewer.scene.models ?? {}).sort())
  for (let cycle = 0; cycle < 3; cycle++) {
    // A new generation must really reload, even when the prior one is cached.
    const current = { ...replacement, manifest: { ...manifest, indexGenerationId: `loading-cycle-${cycle}` } }
    await page.evaluate(async model => {
      window.__loadingState.full = false
      ;(await import('/tests/e2e/walkHarness.tsx')).render({ models: [model] })
    }, current)
    await expect(page.getByRole('button', { name: 'Avbryt laddning', exact: true })).toBeVisible()
    await expect.poll(sceneModels).toHaveLength(2)
    await page.getByRole('button', { name: 'Avbryt laddning', exact: true }).click()
    await expect(page.locator('.wb-model-loading')).toHaveCount(0)
    await expect(page.locator('.wb-viewport-footer')).toContainText('Arkitektur')
    await expect.poll(sceneModels).toEqual(['model:original:loading-g1'])
    await expect.poll(() => page.evaluate(() => window.__loadingState.cancellations)).toBe(cycle + 1)
    await page.evaluate(async model => (await import('/tests/e2e/walkHarness.tsx')).render({ models: [model] }), original)
    await expect(page.locator('.wb-viewport-error')).toHaveCount(0)
    await page.evaluate(async model => {
      window.__loadingState.full = true
      ;(await import('/tests/e2e/walkHarness.tsx')).render({ models: [model] })
    }, current)
    await expect(page.locator('.wb-viewport-footer')).toContainText('Ventilation')
    await expect(page.locator('.wb-model-loading')).toHaveCount(0)
    await expect.poll(sceneModels).toEqual(['model:original:loading-g1', `model:replacement:loading-cycle-${cycle}`])
    await page.evaluate(async model => (await import('/tests/e2e/walkHarness.tsx')).render({ models: [model] }), original)
    await expect(page.locator('.wb-viewport-footer')).toContainText('Arkitektur')
    await expect.poll(sceneModels).toEqual(['model:original:loading-g1', `model:replacement:loading-cycle-${cycle}`])
  }

  // Restart while a committed model and an aborted replacement both existed.
  await page.evaluate(async model => {
    window.__loadingState.full = false
    ;(await import('/tests/e2e/walkHarness.tsx')).render({ models: [model] })
  }, replacement)
  await expect.poll(sceneModels).toHaveLength(2)
  await page.getByRole('button', { name: 'Avbryt laddning', exact: true }).click()
  await page.evaluate(() => { window.__loadingState.full = true })
  await page.getByRole('button', { name: 'Starta om 3D', exact: true }).click()
  await expect(page.locator('.wb-viewport-footer')).toContainText('Ventilation')
  await expect(page.locator('.wb-model-loading')).toHaveCount(0)
  await expect.poll(sceneModels).toEqual(['model:replacement:loading-g1'])
  await page.locator('canvas').dispatchEvent('webglcontextlost', { cancelable: true })
  await expect(page.getByRole('alert')).toContainText('Grafiken avbröts.')
  await page.getByRole('button', { name: 'Starta om 3D', exact: true }).click()
  await expect(page.locator('.wb-model-loading')).toHaveCount(0)
  await expect(page.getByRole('alert')).toHaveCount(0)
  await expect.poll(sceneModels).toEqual(['model:replacement:loading-g1'])
  await page.evaluate(async object => {
    const h = await import('/tests/e2e/walkHarness.tsx')
    const prototype = Object.getPrototypeOf(Object.values(h.viewer.scene.models)[0]); const createMesh = prototype.createMesh
    window.__loadingState.cpuCreated = 0
    prototype.createMesh = function (config) {
      const accepted = createMesh.call(this, config)
      if (this.id.includes('cpu-load') && ++window.__loadingState.cpuCreated === 64) {
        const cancelWhenRendered = () => {
          // Browser tasks and React's pending loading UI need CPU yields.
          const cancel = [...document.querySelectorAll('button')].find(button => button.textContent === 'Avbryt laddning')
          if (cancel) cancel.click()
          else if (window.__loadingState.cpuCreated < 4096) setTimeout(cancelWhenRendered, 0)
        }
        setTimeout(cancelWhenRendered, 0)
      }
      return accepted
    }
    const fetch = window.fetch.bind(window)
    const objects = Array.from({ length: 4096 }, (_, index) => ({ ...object, id: `cpu-${index}` }))
    const data = { format: 'mesh-json', indexGenerationId: 'cpu-g1', objects }
    window.fetch = async (input, init) => String(input).endsWith('/loading-cpu') ? new Response(JSON.stringify(data)) : fetch(input, init)
    h.render({ models: [{ id: 'cpu-load', name: 'CPU-avbrott', artifactUrl: '/loading-cpu', manifest: { ...data, format: 'mesh-json', objects: [] } }] })
  }, floor)
  await expect(page.getByRole('alert')).toContainText('Laddningen avbröts.')
  await expect(page.locator('.wb-model-loading')).toHaveCount(0)
  await expect.poll(sceneModels).toEqual(['model:replacement:loading-g1'])
  const createdBeforeAbort = await page.evaluate(() => window.__loadingState.cpuCreated)
  expect(createdBeforeAbort).toBeGreaterThanOrEqual(64)
  expect(createdBeforeAbort).toBeLessThan(4096)
  expect(await page.evaluate(() => [...window.__loadingState.destroyed.values()].every(count => count === 1))).toBe(true)
  expect(errors).toEqual([])
})

declare global {
  interface Window { __loadingState: { full: boolean; cancellations: number; destroyed: Map<object, number>; cpuCreated?: number } }
}
