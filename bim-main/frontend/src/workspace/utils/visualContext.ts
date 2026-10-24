import type { ObjectRef, VisualCaptureInput } from '../types'

// Recognized complete inventory clauses can cover a whole model even in a mixed question.
// Explicit local references and remaining count qualifiers keep the object filter.
export function objectRefForQuestion(question: string, objectRef?: ObjectRef): ObjectRef | undefined {
  const text = question.toLocaleLowerCase('sv-SE').trim().replace(/[?.!]+$/, '').trim().replace(/\s+/g, ' ')
  if (/\b(?:detta|denna|det här|det valda|det markerade|valt|valda|markerat|markerade)\s+(?:objekt(?:et|en)?|rör(?:et|en)?|vägg(?:en|arna)?|fönst(?:er|ret|ren)|dörr(?:en|arna)?)\b/.test(text)) return objectRef
  const noun = '(?:dörr(?:ar|arna)?|fönster|fönstren|rum|rummen|vägg(?:ar|arna)?|rör|rören|rörledningar|objekt|objekten|våning(?:ar|arna)?|våningsplan|plan|ifc[a-z0-9_]+)'
  const suffix = '(?: finns(?: det)?| finns det i valt underlag| i valt underlag| i valda modeller)?'
  const count = new RegExp(`^(?:hur många |räkna (?:alla )?|antal (?:av )?)${noun}${suffix}$`)
  const sum = new RegExp(`^(?:summera |vad är summan av )[\\w]+(?:\\.[\\w]+)+ för (?:alla )?${noun}${suffix}$`)
  const clauses = text.split(/\s+(?:och|samt)\s+/)
  return clauses.some(clause => count.test(clause) || sum.test(clause)) ? undefined : objectRef
}

/** Pixels cannot be narrowed by filtering their metadata after capture. */
export function assertVisualScope(capture: VisualCaptureInput, versionIds?: string[], objectRef?: ObjectRef) {
  const rendered = capture.kind === 'drawing' ? [capture.drawing?.versionId] : capture.models.map(model => model.versionId)
  if (!rendered.length || rendered.some(id => !id)) throw new Error('Bilden saknar ett identifierat underlag. Öppna vyn igen.')
  if (versionIds && rendered.some(id => !versionIds.includes(id!))) throw new Error('Vyn visar filer utanför frågans urval. Anpassa filurvalet eller ta bort bilden innan du skickar.')
  if (capture.kind === 'model' && capture.models.some(model => !model.indexGenerationId)) throw new Error('Modellens generation är okänd. Öppna modellen igen innan du skickar bilden.')
  if (objectRef && capture.kind === 'model' && capture.models.some(model => model.versionId !== objectRef.versionId)) throw new Error('Objektfrågan avser en modell men bilden visar flera. Dölj övriga modeller eller ta bort bilden från frågan.')
}
