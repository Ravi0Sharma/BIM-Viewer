import { afterEach, describe, expect, it, vi } from 'vitest'
import { ApiError, saveIssue, streamMessage } from '../api'
import type { IssueDraft } from '../types'

afterEach(() => vi.unstubAllGlobals())

function stream(chunks: Uint8Array[]) {
  return new Response(new ReadableStream<Uint8Array>({ start(controller) { chunks.forEach(chunk => controller.enqueue(chunk)); controller.close() } }), { headers: { 'Content-Type': 'text/event-stream' } })
}

describe('versionsbunden chattström', () => {
  it('bevarar UTF-8 och CRLF över godtyckliga nätverksgränser och läser sista eventet en gång', async () => {
    const body = 'event: citations\r\ndata: {"requestId":"request-a","citations":[{"documentId":"doc","versionId":"rev-a","page":2}]}\r\n\r\nevent: token\r\ndata: {"token":"Rör på våning två"}\r\n\r\nevent: done\r\ndata: {"status":"completed"}'
    const encoded = new TextEncoder().encode(body)
    // Split every byte: includes UTF-8 sequences and the CR/LF pair.
    const fetch = vi.fn().mockResolvedValue(stream(Array.from(encoded, byte => new Uint8Array([byte]))))
    vi.stubGlobal('fetch', fetch)
    const events: [string, unknown][] = []; const controller = new AbortController()
    await streamMessage('conversation-a', { message: 'Fråga', requestId: 'request-a', versionIds: ['rev-a'] }, (name, payload) => events.push([name, payload]), controller.signal)
    expect(events.map(([name]) => name)).toEqual(['citations', 'token', 'done'])
    expect(events[0][1]).toMatchObject({ citations: [{ versionId: 'rev-a', page: 2 }] })
    expect(events[1][1]).toEqual({ token: 'Rör på våning två' })
    expect(fetch.mock.calls[0][1].signal).toBe(controller.signal)
    expect(JSON.parse(fetch.mock.calls[0][1].body)).toEqual({ message: 'Fråga', requestId: 'request-a', versionIds: ['rev-a'] })
  })

  it('behandlar tappad terminalkvittens som ett fel, även om token redan kommit', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(stream([new TextEncoder().encode('event: token\ndata: {"token":"delvis svar"}\n\n')])))
    const received: string[] = []
    await expect(streamMessage('conversation-a', { message: 'Fråga', requestId: 'r', versionIds: [] }, event => received.push(event), new AbortController().signal)).rejects.toThrow('innan svaret bekräftades')
    expect(received).toEqual(['token'])
  })

  it('visar HTTP-fel före första eventet', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(JSON.stringify({ detail: 'Dokumentrevisionen är inte indexerad' }), { status: 409 })))
    await expect(streamMessage('c', { message: 'Fråga', requestId: 'r', versionIds: ['a'] }, () => {}, new AbortController().signal)).rejects.toThrow('Dokumentrevisionen är inte indexerad')
  })
})

describe('problemregistreringens skrivkontrakt', () => {
  const draft: IssueDraft = { title: 'Läckage', description: 'Beskrivning', status: 'open', location: { kind: 'drawing', versionId: 'rev-a', page: 1, point: [20, 40] }, sources: [{ documentId: 'doc-a', versionId: 'rev-a', page: 1, index: 1, filename: 'A.pdf' }], createRequestId: 'same-create-id' }
  it('behåller createRequestId vid återförsök och skickar endast tillåtna källfält', async () => {
    const fetch = vi.fn().mockImplementation(async () => new Response('{}'))
    vi.stubGlobal('fetch', fetch)
    await saveIssue('building-a', draft); await saveIssue('building-a', draft)
    const bodies = fetch.mock.calls.map(call => JSON.parse(call[1].body))
    expect(bodies[0]).toEqual(bodies[1])
    expect(bodies[0].createRequestId).toBe('same-create-id')
    expect(bodies[0].sources).toEqual([{ documentId: 'doc-a', versionId: 'rev-a', page: 1 }])
    expect(bodies[0]).not.toHaveProperty('entityRevision')
  })

  it('använder entityRevision vid ändring och avvisar en gammal revision', async () => {
    const fetch = vi.fn().mockResolvedValue(new Response(JSON.stringify({ detail: 'Stale entityRevision' }), { status: 409 }))
    vi.stubGlobal('fetch', fetch)
    try { await saveIssue('building-a', { ...draft, id: 'issue-a', entityRevision: 3 }); throw new Error('Expected conflict') }
    catch (error) { expect(error).toBeInstanceOf(ApiError); expect((error as ApiError).status).toBe(409); expect((error as Error).message).toContain('ditt utkast finns kvar') }
    const [url, options] = fetch.mock.calls[0]
    expect(url).toBe('/api/v1/issues/issue-a'); expect(options.method).toBe('PATCH')
    const sent = JSON.parse(options.body); expect(sent.entityRevision).toBe(3); expect(sent).not.toHaveProperty('id'); expect(sent).not.toHaveProperty('createRequestId')
    expect(draft.createRequestId).toBe('same-create-id')
  })

  it('bevarar modellgeneration och anteckningsrevision utan presentationsfält', async () => {
    const fetch = vi.fn().mockResolvedValue(new Response('{}')); vi.stubGlobal('fetch', fetch)
    await saveIssue('building-a', { ...draft, sources: [
      { kind: 'model', documentId: 'model-a', versionId: 'v1', objectId: 'pump', indexGenerationId: 'g1', title: 'Titel', index: 2 },
      { kind: 'entityRevision', buildingId: 'building-a', entityId: 'note-a', entityRevision: 3, entityKind: 'issue', excerpt: 'Sparad text', title: 'Titel', index: 1, sourceVersionId: 'v1', sourceObjectId: 'pump' },
    ] })
    expect(JSON.parse(fetch.mock.calls[0][1].body).sources).toEqual([
      { kind: 'model', documentId: 'model-a', versionId: 'v1', objectId: 'pump', indexGenerationId: 'g1' },
      { kind: 'entityRevision', buildingId: 'building-a', entityId: 'note-a', entityRevision: 3, entityKind: 'issue', excerpt: 'Sparad text' },
    ])
  })
})
