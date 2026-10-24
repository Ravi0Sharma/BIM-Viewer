import { describe, expect, it } from 'vitest'
import { buildingContentGroups, contentSearch, latestVersion, matchesContentLevel, publishedVersion, UNLINKED_LEVEL, versionStatus, type ContentVersion } from '../utils/buildingContent'
import type { Workspace } from '../types'

const ready: ContentVersion = { id: 'a', revision: 'A', filename: 'arkiv-plan.pdf', status: 'ready', indexStatus: 'ready' }
const failed: ContentVersion = { id: 'b', revision: 'B', filename: 'ny-plan.pdf', status: 'failed', indexStatus: 'failed' }
const file = { title: 'Entréplan', currentVersionId: 'a', versions: [ready, failed] }

describe('building register identities and status', () => {
  it('keeps published A separate from failed B and never invents a current version', () => {
    expect(publishedVersion(file)).toBe(ready)
    expect(latestVersion(file)).toBe(failed)
    expect(publishedVersion({ ...file, currentVersionId: null })).toBeUndefined()
    expect(publishedVersion({ ...file, currentVersionId: 'missing' })).toBeUndefined()
    expect(publishedVersion({ ...file, currentVersionId: 'b' })).toBeUndefined()
  })

  it('keeps a ready revision available after failed reindexing without guessing cancellation', () => {
    const reindexed = { ...ready, indexStatus: 'failed' }
    expect(publishedVersion({ currentVersionId: 'a', versions: [reindexed] })).toBe(reindexed)
    expect(versionStatus(reindexed)).toEqual({ label: 'Öppningsbar · indexering misslyckades', tone: 'failed' })
    expect(versionStatus(failed).label).toBe('Bearbetning misslyckades')
    expect(versionStatus({ ...failed, status: 'cancelled' }).label).toBe('Avbruten')
  })

  it.each([
    ['uploaded', 'queued', 'I kö'], ['processing', 'running', 'Bearbetas'],
    ['ready', 'queued', 'Öppningsbar · indexering i kö'], ['ready', 'ready', 'Öppningsbar'],
  ])('describes status %s/index %s honestly', (status, indexStatus, label) => {
    expect(versionStatus({ ...ready, status, indexStatus }).label).toBe(label)
  })

  it('returns exact historical filename matches and handles Swedish case and blank queries', () => {
    const result = contentSearch(file, ' ARKIV ')
    expect(result.matches).toBe(true)
    expect(result.titleMatch).toBe(false)
    expect(result.matchingVersions).toEqual([ready])
    expect(contentSearch(file, 'ENTRÉ').titleMatch).toBe(true)
    expect(contentSearch(file, 'saknas').matches).toBe(false)
    expect(contentSearch(file, '  ')).toEqual({ matches: true, titleMatch: true, matchingVersions: [] })
  })

  it('separates exact building levels from unlinked files without name/elevation guesses', () => {
    expect(matchesContentLevel({ levelId: 'building-level' }, 'building-level')).toBe(true)
    expect(matchesContentLevel({ levelId: 'ifc-guid' }, 'building-level')).toBe(false)
    expect(matchesContentLevel({ levelId: null }, 'building-level')).toBe(false)
    expect(matchesContentLevel({}, UNLINKED_LEVEL)).toBe(true)
    expect(matchesContentLevel({ levelId: 'building-level' }, UNLINKED_LEVEL)).toBe(false)
    expect(matchesContentLevel({}, '')).toBe(true)
  })

  it('groups and filters every file once while applying the same search to BIM and PDF', () => {
    const docVersion = { ...ready, status: 'ready' as const, documentId: 'drawing', pageCount: 1, indexStatus: 'ready', createdAt: '' }
    const workspace: Workspace = {
      building: { id: 'building', name: 'Prov' }, levels: [], issues: [], conversations: [], jobs: [],
      models: [{ id: 'model', title: 'Arkitektur', discipline: 'A', versions: [{ ...ready, filename: 'arkiv.ifc', modelId: 'model' }] }],
      documents: [
        { id: 'drawing', title: 'Plan', kind: 'drawing', discipline: 'A', levelId: 'ground', versions: [docVersion, { ...docVersion, id: 'revision-2' }] },
        { id: 'report', title: 'OVK', kind: 'report', discipline: 'V', versions: [{ ...docVersion, filename: 'rapport.pdf' }] },
      ],
    }
    const all = buildingContentGroups(workspace)
    expect([all.models.length, all.drawings.length, all.documents.length]).toEqual([1, 1, 1])
    const search = buildingContentGroups(workspace, 'arkiv')
    expect([search.models.length, search.drawings.length, search.documents.length]).toEqual([1, 1, 0])
    const floor = buildingContentGroups(workspace, '', 'ground')
    expect([floor.models.length, floor.drawings.length, floor.documents.length]).toEqual([0, 1, 0])
    const unlinked = buildingContentGroups(workspace, '', UNLINKED_LEVEL)
    expect([unlinked.models.length, unlinked.drawings.length, unlinked.documents.length]).toEqual([1, 0, 1])
  })
  it('filters only confirmed current plan pages and keeps historical links out of current levels', () => {
    const version = { ...ready, documentId: 'doc', pageCount: 2, indexStatus: 'ready', status: 'ready' as const, createdAt: '' }
    const link = { id: 'link', buildingId: 'b', documentId: 'doc', versionId: ready.id, page: 2, levelIds: ['l1', 'l2'], confirmed: true, entityRevision: 1, confirmedAt: '', createdAt: '' }
    const doc = { id: 'doc', title: 'Mixed', kind: 'report' as const, discipline: '', currentVersionId: ready.id, versions: [version, { ...version, id: 'new' }], planPages: [link] }
    expect(matchesContentLevel(doc, 'l2')).toBe(true)
    expect(matchesContentLevel(doc, UNLINKED_LEVEL)).toBe(false)
    expect(matchesContentLevel({ ...doc, currentVersionId: 'new' }, 'l2')).toBe(false)
    expect(matchesContentLevel({ ...doc, planPages: [{ ...link, confirmed: false }] }, 'l2')).toBe(false)
    expect(matchesContentLevel({ ...doc, planPages: [{ ...link, page: 3 }] }, 'l2')).toBe(false)
  })

})
