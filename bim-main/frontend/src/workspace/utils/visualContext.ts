import type { Message, ObjectRef } from '../types'

export function hasGraphResult(message: Pick<Message, 'searchScope' | 'searchCoverage' | 'toolResults'>): boolean {
  return Boolean(message.searchScope?.structuredQuery?.graph
    || message.searchCoverage?.calculationFallback?.scope?.structuredQuery?.graph
    || message.searchCoverage?.queryKind === 'graph'
    || message.toolResults?.some(result => result.coverage?.queryKind === 'graph'))
}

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
  const wallRelation = /^(?:hur många (?:fönster|dörrar) (?:har|finns (?:i|på))|(?:räkna|antal) (?:fönster|dörrar) (?:i|på)) (?:den |den här |den valda |valda )?väggen[?.!]*$/
  if (clauses.some(clause => wallRelation.test(clause))) return objectRef
  return clauses.some(clause => count.test(clause) || sum.test(clause)) ? undefined : objectRef
}
