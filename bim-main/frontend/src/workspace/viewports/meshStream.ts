import type { ModelObject } from './types'
import type { LoadWork } from './loadWork'

// The converter writes metadata followed by the objects array. Decode one object
// at a time, avoiding a single V8 string for Sixty5's 673 MB JSON response.
export async function* meshObjects(response: Response, signal?: AbortSignal, work?: LoadWork): AsyncGenerator<ModelObject> {
  if (!response.body) throw new Error('Modellens dataström saknas.')
  const reader = response.body.getReader(); const decoder = new TextDecoder()
  const cancel = () => { void reader.cancel().catch(() => {}) }
  signal?.addEventListener('abort', cancel, { once: true })
  let buffer = ''; let header = false; let closed = false; let separator = false; let allowEnd = true
  let start = -1; let position = 0; let depth = 0; let quoted = false; let escaped = false
  try {
    while (true) {
      signal?.throwIfAborted()
      const { value, done } = await reader.read()
      signal?.throwIfAborted()
      buffer += decoder.decode(value, { stream: !done })
      if (!header) {
        const marker = /"objects"\s*:\s*\[/.exec(buffer)
        if (marker) {
          const metadata = JSON.parse(buffer.slice(0, marker.index) + '"objects":[]}')
          if (metadata.format !== 'mesh-json') throw new Error('Modellformatet stöds inte av denna visare.')
          buffer = buffer.slice(marker.index + marker[0].length); header = true
        }
      }
      if (header && !closed) {
        for (let i = position; i < buffer.length; i++) {
          if (i % 8192 === 0) { const pause = work?.checkpoint(); if (pause) await pause }
          const char = buffer[i]
          if (start < 0) {
            if (/\s/.test(char)) continue
            if (char === ']' && (separator || allowEnd)) { closed = true; buffer = buffer.slice(i + 1); break }
            if (separator) {
              if (char !== ',') throw new Error('Ogiltig avgränsning i modellfilen.')
              separator = false; allowEnd = false; continue
            }
            if (char !== '{') throw new Error('Ogiltigt objekt i modellfilen.')
            start = i; depth = 1; continue
          }
          // Long numeric arrays need no per-character JavaScript work. Bound each
          // native scan so cancellation and cooperative priority remain responsive.
          if (!quoted && char !== '{' && char !== '}' && char !== '"') {
            const end = Math.min(i + 8192, buffer.length)
            const next = buffer.slice(i, end).search(/[{}"]/)
            i = next < 0 ? end - 1 : i + next - 1
            const pause = work?.checkpoint(); if (pause) await pause
            continue
          }
          if (quoted) {
            if (escaped) escaped = false
            else if (char === '\\') escaped = true
            else if (char === '"') quoted = false
          } else if (char === '"') quoted = true
          else if (char === '{') depth++
          else if (char === '}' && --depth === 0) {
            const object = JSON.parse(buffer.slice(start, i + 1)) as ModelObject
            buffer = buffer.slice(i + 1); i = -1; start = -1; separator = true
            yield object
            signal?.throwIfAborted()
          }
        }
        position = closed ? 0 : buffer.length
        // Between objects there is no incomplete JSON to retain.
        if (!closed && start < 0) { buffer = ''; position = 0 }
      }
      if (done) break
    }
    if (!header || !closed || buffer.trim() !== '}') throw new Error('Modellfilens dataström är ofullständig.')
  } finally {
    signal?.removeEventListener('abort', cancel)
    await reader.cancel().catch(() => {}); reader.releaseLock()
  }
}
