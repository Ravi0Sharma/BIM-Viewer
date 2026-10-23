/** A view filter binds each storey to its exact model revision and generation. */
export const storeyKey = (version: string, generation: string | undefined, id: string) => JSON.stringify([version, generation ?? '', id])
export function decodeStoreys(value: string): string[] {
  if (!value.startsWith('levels:')) return []
  try {
    const parsed: unknown = JSON.parse(value.slice(7))
    return Array.isArray(parsed) && parsed.every(key => typeof key === 'string') ? [...new Set(parsed)] : []
  } catch { return [] }
}
export function encodeStoreys(keys: string[]): string { return keys.length ? `levels:${JSON.stringify([...new Set(keys)])}` : '' }
