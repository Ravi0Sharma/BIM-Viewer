import { useEffect, useRef, useState } from 'react'
import * as api from '../api'
import type { ObjectReview, ReviewDetails, ReviewOverlay, ReviewProperty, ReviewQuery, ReviewRequest, ReviewRow } from '../reviewTypes'
import '../styles/ObjectReview.css'

type Props = {
  buildingId: string; request: ReviewRequest | null
  onOverlay: (overlay: ReviewOverlay | null) => void
  onFocus: (row: ReviewRow) => void; onClose: () => void
}
const operators: Record<ReviewProperty['operator'], string> = { missing: 'Saknas eller är tom', exists: 'Finns', eq: 'Är lika med', ne: 'Är inte lika med', gt: 'Större än', gte: 'Minst', lt: 'Mindre än', lte: 'Högst' }

export function ObjectReviewPanel({ buildingId, request, onOverlay, onFocus, onClose }: Props) {
  const [review, setReview] = useState<ObjectReview | null>(null)
  const [query, setQuery] = useState<ReviewQuery>({})
  const [name, setName] = useState('')
  const [saved, setSaved] = useState<{ id: string; title: string }[]>([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [details, setDetails] = useState<ReviewDetails | null>(null)
  const operation = useRef<AbortController | null>(null)
  const detailOperation = useRef<AbortController | null>(null)
  const overlayCallback = useRef(onOverlay); overlayCallback.current = onOverlay
  const dirty = !!review && JSON.stringify(query) !== JSON.stringify(review.query)
  const filterSummary = review ? [
    query.objectTypes?.join(', ') || 'Alla IFC-typer',
    query.modelLevels?.length ? query.modelLevels.map(level => {
      const option = review.options.levels.find(item => item.versionId === level.versionId && item.indexGenerationId === level.indexGenerationId && item.levelId === level.levelId)
      return option ? `${option.name} (${option.modelTitle})` : level.levelId
    }).join(', ') : query.levelId ?? 'Alla våningar',
    ...(query.properties ?? []).map(prop => `${prop.path || 'Välj egenskap'}: ${operators[prop.operator]}${prop.value !== undefined ? ` ${prop.value} ${prop.unit ?? ''}` : ''}`),
    query.relations?.length ? `${query.relations.length} relationsfilter` : '',
    review.scope.objectRef ? `Objekt: ${review.scope.objectRef.objectId}` : '',
  ].filter(Boolean).join(' · ') : ''

  async function load(action: (signal: AbortSignal) => Promise<ObjectReview>, keepOverlay = false) {
    operation.current?.abort(); detailOperation.current?.abort()
    const controller = new AbortController(); operation.current = controller
    setBusy(true); setError(''); setDetails(null)
    try {
      const next = await action(controller.signal)
      const members = !keepOverlay && !next.clarification ? await api.objectReviewMembers(buildingId, next.id, controller.signal) : null
      if (controller.signal.aborted) return
      setReview(next); setQuery(structuredClone(next.query)); setName(next.title ?? next.question.slice(0, 200))
      if (!keepOverlay) overlayCallback.current(members ? { id: next.id, models: next.options.models, members } : null)
    } catch (cause) { if (!controller.signal.aborted) setError((cause as Error).message) }
    finally { if (!controller.signal.aborted) setBusy(false) }
  }

  useEffect(() => {
    const controller = new AbortController()
    void api.listObjectReviews(buildingId, controller.signal).then(setSaved).catch(cause => { if (!controller.signal.aborted) setError(cause.message) })
    return () => { controller.abort(); operation.current?.abort(); detailOperation.current?.abort(); overlayCallback.current(null) }
  }, [buildingId])
  useEffect(() => {
    if (request) void load(signal => api.prepareObjectReview(buildingId, request, signal))
  }, [request])

  const apply = () => {
    if (!review) return
    void load(signal => api.prepareObjectReview(buildingId, {
      question: review.question, versionIds: review.scope.versionIds,
      generations: Object.fromEntries(review.scope.generations.map(item => [item.versionId, item.indexGenerationId])),
      objectRef: review.scope.objectRef ?? undefined, query,
    }, signal))
  }
  const save = async () => {
    if (!review || dirty) return
    await load(signal => api.saveObjectReview(buildingId, review.id, name, review.entityRevision, signal), true)
    const controller = operation.current
    if (controller && !controller.signal.aborted) {
      try { const items = await api.listObjectReviews(buildingId, controller.signal); if (!controller.signal.aborted) setSaved(items) }
      catch (cause) { if (!controller.signal.aborted) setError((cause as Error).message) }
    }
  }
  const select = async (row: ReviewRow, index: number) => {
    if (!review) return
    detailOperation.current?.abort(); const controller = new AbortController(); detailOperation.current = controller
    setDetails(null)
    if (row.renderable) onFocus(row)
    try { const data = await api.objectReviewDetails(buildingId, review.id, review.offset + index, controller.signal); if (!controller.signal.aborted) setDetails(data) }
    catch (cause) { if (!controller.signal.aborted) setError((cause as Error).message) }
  }
  const setProperty = (index: number, patch: Partial<ReviewProperty>) => setQuery(previous => ({ ...previous, properties: previous.properties?.map((prop, i) => i === index ? { ...prop, ...patch } : prop) }))

  return <section className="object-review" aria-label="Objektgranskning" aria-busy={busy}>
    <header><strong>Objektgranskning</strong><select aria-label="Sparade granskningar" value={review?.title ? review.id : ''} disabled={busy} onChange={event => { if (event.target.value) void load(signal => api.getObjectReview(buildingId, event.target.value, 0, signal)) }}><option value="">Öppna sparad granskning…</option>{saved.map(item => <option key={item.id} value={item.id}>{item.title}</option>)}</select><button className="text-button" onClick={onClose}>Stäng granskning</button></header>
    {error && <p role="alert" className="inline-error">{error}</p>}
    {busy && <p role="status">Hämtar fryst urval…</p>}
    {!review && !busy && <p>Skriv en objektfråga i chatten och välj Granska urval, eller öppna en sparad granskning.</p>}
    {review && <>
      <p>{review.question}</p>
      <details className="review-filters" open={review.clarification ? true : undefined}><summary>Synliga filter · {filterSummary} {dirty ? '· ändringar ej tillämpade' : ''}</summary>
        <fieldset disabled={busy}><div className="review-filter-grid">
          <label>IFC-typer <small>Tomt val betyder alla typer</small><select multiple aria-label="Granskningens IFC-typer" value={query.objectTypes ?? []} onChange={event => setQuery({ ...query, objectTypes: Array.from(event.target.selectedOptions, option => option.value) })}>{[...new Set([...review.options.objectTypes, ...query.objectTypes ?? []])].map(kind => <option key={kind}>{kind}</option>)}</select></label>
          <label>Modellvåningar <small>Tomt val betyder alla våningar</small><select multiple aria-label="Granskningens modellvåningar" value={(query.modelLevels ?? []).map(level => JSON.stringify(level))} onChange={event => { const levels = Array.from(event.target.selectedOptions, option => JSON.parse(option.value)); const { levelId: _old, ...rest } = query; setQuery({ ...rest, modelLevels: levels.length ? levels : undefined }) }}>{review.options.levels.map(({ name: label, modelTitle, ...ref }) => <option key={JSON.stringify(ref)} value={JSON.stringify(ref)}>{label} · {modelTitle}</option>)}</select></label>
        </div>
        {query.levelId && <p>Exakt äldre vånings-ID: {query.levelId} <button type="button" onClick={() => { const { levelId: _, ...rest } = query; setQuery(rest) }}>Ta bort</button></p>}
        {(query.properties ?? []).map((prop, index) => <div className="review-property" key={index}>
          <input aria-label={`Egenskap ${index + 1}`} placeholder="Pset_DoorCommon.FireRating" list="review-properties" value={prop.path} onChange={event => setProperty(index, { path: event.target.value })} />
          <select aria-label={`Villkor ${index + 1}`} value={prop.operator} onChange={event => setProperty(index, { operator: event.target.value as ReviewProperty['operator'], value: undefined, unit: undefined })}>{Object.entries(operators).map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select>
          {!['exists', 'missing'].includes(prop.operator) && <><input aria-label={`Värde ${index + 1}`} value={String(prop.value ?? '')} onChange={event => { const raw = event.target.value; setProperty(index, { value: /^-?\d+(\.\d+)?$/.test(raw) ? Number(raw) : raw === 'true' ? true : raw === 'false' ? false : raw }) }} /><input aria-label={`Enhet ${index + 1}`} placeholder="Enhet, t.ex. mm" value={prop.unit ?? ''} onChange={event => setProperty(index, { unit: event.target.value || undefined })} /></>}
          <button type="button" onClick={() => setQuery({ ...query, properties: query.properties?.filter((_, i) => i !== index) })}>Ta bort villkor</button>
        </div>)}
        <datalist id="review-properties">{review.options.propertyPaths.map(path => <option key={path} value={path} />)}</datalist>
        <button className="text-button" onClick={() => setQuery({ ...query, properties: [...query.properties ?? [], { path: '', operator: 'missing' }] })}>+ Egenskapsvillkor</button>
        {!!query.relations?.length && <div>Relationsfilter: <pre>{JSON.stringify(query.relations, null, 2)}</pre><button onClick={() => setQuery({ ...query, relations: [] })}>Ta bort relationsfilter</button></div>}
        <button className="button small" onClick={apply}>Tillämpa filter</button></fieldset>
      </details>
      {review.clarification ? <p role="alert">{review.clarification}</p> : <>
        <p role="status"><strong>{review.count} objekt i urvalet.</strong> {review.coverage.complete ? 'Urval från indexerade uppgifter.' : 'Begränsat underlag: resultatet är inte ett fullständighetsintyg.'} {dirty && 'Tabell och 3D visar senast tillämpade filter.'}</p>
        <details><summary>Frysta underlag och täckning</summary>{review.options.models.map(model => <p key={model.versionId}>{model.title} · {model.revision} · generation <code>{model.indexGenerationId}</code></p>)}{review.scope.objectRef && <p>Begränsat till objekt {review.scope.objectRef.objectId}</p>}<p>Objekt räknas per modellrevision. Samma byggdel i flera modeller kan räknas flera gånger. Saknat värde avser indexet; kontrollera originalet. Objekt utan geometri finns i tabellen men kan inte markeras i 3D.</p>{review.coverage.files.map(file => <p key={file.versionId}>{file.status}{!!file.filterUnknownCount && ` · ${file.filterUnknownCount} objekt med osäkra filtervärden`}{!!file.warnings?.length && ` · ${file.warnings.length} extraktionsvarningar`}</p>)}</details>
        <div className="review-save"><input aria-label="Granskningens namn" maxLength={200} value={name} onChange={event => setName(event.target.value)} /><button className="button small" disabled={busy || dirty || !name.trim()} onClick={() => void save()}>{review.title ? 'Spara namn' : 'Spara granskning'}</button>{review.title && <span>Sparad · {review.title}</span>}</div>
        <div className="review-table-wrap"><table><thead><tr><th>Objekt</th><th>IFC-typ</th><th>Våning</th><th>Underlag</th><th>Bedömning</th></tr></thead><tbody>{review.rows.map((row, index) => <tr key={`${row.versionId}:${row.indexGenerationId}:${row.objectId}`}><td><button disabled={busy} className="text-button" onClick={() => void select(row, index)}>{row.name}</button><small>{row.objectId}{!row.renderable && ' · utan geometri'}</small></td><td>{row.type}</td><td>{row.level}</td><td>{review.options.models.find(model => model.versionId === row.versionId)?.title} · {review.options.models.find(model => model.versionId === row.versionId)?.revision}</td><td>{row.assessment}</td></tr>)}</tbody></table></div>
        <nav aria-label="Granskningssidor"><button disabled={busy || dirty || review.offset === 0} onClick={() => void load(signal => api.getObjectReview(buildingId, review.id, Math.max(0, review.offset - 100), signal), true)}>Föregående</button><span>{review.count ? review.offset + 1 : 0}–{Math.min(review.offset + 100, review.count)} av {review.count}</span><button disabled={busy || dirty || review.offset + 100 >= review.count} onClick={() => void load(signal => api.getObjectReview(buildingId, review.id, review.offset + 100, signal), true)}>Nästa</button></nav>
      </>}
      {details && <section aria-label="Granskat objekts egenskaper"><h3>{details.name}</h3><p>{details.assessment} · {details.objectId}</p><button className="text-button" onClick={() => setDetails(null)}>Stäng egenskaper</button><table><thead><tr><th>Egenskap</th><th>Värde</th></tr></thead><tbody>{details.properties.map((prop, index) => <tr key={index}><td>{prop.path}</td><td>{String(prop.value ?? 'Tomt')} {prop.unit}</td></tr>)}</tbody></table>{!details.properties.length && <p>Inga lästa egenskaper.</p>}</section>}
    </>}
  </section>
}
