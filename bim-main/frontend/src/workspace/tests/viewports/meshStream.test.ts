import { describe, expect, it } from 'vitest'
import { meshObjects } from '../../viewports/meshStream'

function response(text: string, size: number) {
  const bytes = new TextEncoder().encode(text); let offset = 0
  return new Response(new ReadableStream({ pull(controller) {
    if (offset >= bytes.length) { controller.close(); return }
    controller.enqueue(bytes.slice(offset, offset += size))
  } }))
}
async function collect(result: Response) { const objects = []; for await (const object of meshObjects(result)) objects.push(object); return objects }

describe('streamed mesh objects', () => {
  const objects = [{ id: 'rör-ä', name: 'Text } ] \\" objects', properties: { nested: { key: 'ö' } }, positions: [1.2, -3, 0], indices: [0] }, { id: 'second', name: 'b' }]
  const json = JSON.stringify({ format: 'mesh-json', warnings: ['quote "objects": ['], objects })
  it('preserves UTF-8, escapes, nested properties and geometry across chunk boundaries', async () => {
    for (const size of [1, 2, 7, 64, 10000]) expect(await collect(response(json, size))).toEqual(objects)
    expect(await collect(response('{"format":"mesh-json","objects":[]}', 1))).toEqual([])
  })
  it('rejects truncated, malformed and unsupported artifacts', async () => {
    for (const text of [json.slice(0, -1), json.slice(0, -20), json + 'unexpected', '{"format":"xkt","objects":[]}', '{"format":"mesh-json","objects":[{},]}', '{"format":"mesh-json","objects":[{}{}]}']) {
      await expect(collect(response(text, 3))).rejects.toThrow()
    }
  })
  it('releases the network reader when the consumer stops early', async () => {
    let cancelled = false
    const result = new Response(new ReadableStream({ start(controller) { controller.enqueue(new TextEncoder().encode('{"format":"mesh-json","objects":[{"id":"first"},')); }, cancel() { cancelled = true } }))
    for await (const object of meshObjects(result)) { expect(object.id).toBe('first'); break }
    expect(cancelled).toBe(true)
  })
  it('aborts a stalled read and releases its stream', async () => {
    let cancelled = false
    const result = new Response(new ReadableStream({ cancel() { cancelled = true } }))
    const abort = new AbortController()
    const iterator = meshObjects(result, abort.signal)
    const pending = iterator.next()
    abort.abort()
    await expect(pending).rejects.toMatchObject({ name: 'AbortError' })
    expect(cancelled).toBe(true)
    expect(result.body?.locked).toBe(false)
  })
  it('does not yield more buffered objects after cancellation', async () => {
    const abort = new AbortController()
    const iterator = meshObjects(response(json, 10000), abort.signal)
    expect((await iterator.next()).value).toEqual(objects[0])
    abort.abort()
    await expect(iterator.next()).rejects.toMatchObject({ name: 'AbortError' })
  })
  it('rejects a pre-aborted load without reading it', async () => {
    const abort = new AbortController(); abort.abort()
    const result = response(json, 10000)
    await expect(meshObjects(result, abort.signal).next()).rejects.toMatchObject({ name: 'AbortError' })
    expect(result.body?.locked).toBe(false)
  })
})
