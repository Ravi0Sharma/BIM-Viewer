import { expect, it, vi } from 'vitest'
import { ApiError } from '../api'
import { sendOutboxItem, type OutboxItem } from '../utils/issueOutbox'
import type { Issue } from '../types'

const fresh = (): OutboxItem => ({ id: 'create-key', buildingId: 'building', createdAt: 0, state: 'local', draft: { createRequestId: 'create-key', title: 'Spricka', description: '', status: 'open', sources: [], location: { kind: 'drawing', versionId: 'old', page: 1, point: [12, 34] } }, files: [{ id: 'file-key', file: new File(['photo'], 'photo.jpg') }] })
const issue = (item: OutboxItem): Issue => ({ ...item.draft, id: 'server-id', entityRevision: 1, attachments: [] })

it('keeps network failures waiting and retries identical create and attachment keys', async () => {
  let item = fresh()
  let checkpoint = structuredClone(item)
  const persist = async (value: OutboxItem) => { checkpoint = structuredClone(value) }
  const save = vi.fn().mockRejectedValueOnce(new ApiError('offline', 0)).mockResolvedValue(issue(item))
  const upload = vi.fn().mockRejectedValueOnce(new ApiError('lost upload reply', 0)).mockResolvedValue({ id: 'attachment' })
  const get = vi.fn().mockResolvedValue({ ...issue(item), entityRevision: 2, attachments: [{ id: 'attachment' }] })
  expect(await sendOutboxItem(item, persist, { save, upload, get })).toBe('waiting')
  item = checkpoint // A reload reconstructs only durable state.
  expect(await sendOutboxItem(item, persist, { save, upload, get })).toBe('waiting')
  expect(checkpoint.issue?.id).toBe('server-id')
  item = checkpoint
  expect(await sendOutboxItem(item, persist, { save, upload, get })).toBe('sent')
  expect(save).toHaveBeenCalledTimes(2)
  expect(save.mock.calls[0][1]).toEqual(save.mock.calls[1][1])
  expect(upload.mock.calls.map(call => call[2])).toEqual(['file-key', 'file-key'])
  expect(checkpoint.files).toEqual([])
  expect(checkpoint.issue?.entityRevision).toBe(2)
  expect(checkpoint.draft.location).toEqual(fresh().draft.location)
})
it('marks permanent record errors separately and never claims an unsent attachment is sent', async () => {
  const item = fresh()
  const save = vi.fn().mockResolvedValue(issue(item))
  const upload = vi.fn().mockRejectedValue(new ApiError('File too large', 413))
  expect(await sendOutboxItem(item, async () => {}, { save, upload, get: vi.fn() })).toBe('failed')
  expect(item.files).toHaveLength(1)
  expect(item.error).toBe('File too large')
})
it('does not call the server if the initial durable checkpoint fails', async () => {
  const save = vi.fn()
  await expect(sendOutboxItem(fresh(), async () => { throw new Error('disk full') }, { save, upload: vi.fn(), get: vi.fn() })).rejects.toThrow('disk full')
  expect(save).not.toHaveBeenCalled()
})
it('keeps an undecodable acknowledgement waiting with the same create key', async () => {
  const item = fresh()
  expect(await sendOutboxItem(item, async () => {}, { save: vi.fn().mockRejectedValue(new SyntaxError('truncated JSON')), upload: vi.fn(), get: vi.fn() })).toBe('waiting')
  expect(item.draft.createRequestId).toBe('create-key')
})
