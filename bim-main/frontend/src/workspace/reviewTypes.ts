import type { ObjectRef } from './types'

export type ReviewLevel = { versionId: string; indexGenerationId: string; levelId: string }
export type ReviewProperty = { path: string; operator: 'eq' | 'ne' | 'gt' | 'gte' | 'lt' | 'lte' | 'exists' | 'missing'; value?: string | number | boolean; unit?: string }
export type ReviewQuery = { objectTypes?: string[]; levelId?: string; modelLevels?: ReviewLevel[]; properties?: ReviewProperty[]; relations?: Record<string, string>[] }
export type ReviewRequest = { question: string; versionIds?: string[]; generations?: Record<string, string>; objectRef?: ObjectRef; query?: ReviewQuery }
export type ReviewModel = { versionId: string; indexGenerationId: string; documentId: string; title: string; revision: string; filename: string }
export type ReviewRow = ObjectRef & { indexGenerationId: string; name: string; type: string; level: string; renderable: boolean; assessment: string }
export type ObjectReview = {
  id: string; title: string | null; question: string; entityRevision: number; createdAt: string
  query: ReviewQuery; clarification: string | null; count: number; offset: number; rows: ReviewRow[]
  scope: { versionIds: string[]; generations: { versionId: string; indexGenerationId: string }[]; objectRef?: ObjectRef | null }
  options: { models: ReviewModel[]; levels: (ReviewLevel & { name: string; modelTitle: string })[]; objectTypes: string[]; propertyPaths: string[] }
  coverage: { complete: boolean; files: { versionId: string; status: string; warnings?: unknown[]; filterUnknownCount?: number }[] }
}
export type ReviewOverlay = { id: string; models: ReviewModel[]; members: ObjectRef[] }
export type ReviewDetails = ReviewRow & { properties: { path: string; value: unknown; unit?: string }[]; relations: Record<string, unknown>[] }
