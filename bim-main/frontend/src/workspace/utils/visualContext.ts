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
  // Material totals cover the selection unless they end with a local reference ("i väggen").
  const material = /^(?:(?:hur många|antal) gipsskivor|(?:hur (?:mycket|mkt)|hur många (?:m2|m²|kvm|kvadratmeter|m3|m³|kubikmeter|kubik)|summera|(?:vilka|visa|lista) [\wåäö]+ (?:som )?(?:innehåller|med|har))\b.*\b(?:gips\w*|betong))\b/
  if (material.test(text) && !/ (?:i|på|för) (?:\S+ )?(?:objektet|objekt|väggen|vägg|bjälklaget)$/.test(text)) return undefined
  return clauses.some(clause => count.test(clause) || sum.test(clause)) ? undefined : objectRef
}

// Network searches use the object as a starting point. Ordinary Search keeps its strict filter.
export function searchAnchor(question: string, objectRef?: ObjectRef) {
  const network = /^(?:(?:vilka|visa|lista|hitta) )?(?:alla )?(?:anteckningar|notes)(?: finns)? (?:längs|i|på|för) (?:hela )?(?:rörsystemet|nätet|rörnätet|anslutna objekt|kopplade objekt|relaterade objekt|grafen)[?.!]*$/i
  const impact = /^(?:vad (?:kan )?påverkas om (?:röret|objektet|(?:detta|det här) (?:rör|objekt)) går sönder(?:[?.!] *vilka problem och ritningar hör dit)?|vilka problem och ritningar hör (?:dit|till (?:röret|objektet)))[?.!]*$/i
  const text = question.trim().replace(/\s+/g, ' ')
  return network.test(text) || impact.test(text) ? { focusRef: objectRef } : { objectRef }
}
