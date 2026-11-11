import type { ObjectRef } from '../types'

export const reviewObjectKey = (ref: ObjectRef) => JSON.stringify([ref.versionId, ref.indexGenerationId ?? null, ref.objectId])
export const reviewMemberSet = (members: ObjectRef[]) => new Set(members.map(reviewObjectKey))
