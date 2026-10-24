import { useEffect, useState } from 'react'
import { Dialog } from './Dialogs'
import * as api from '../api'
import { isEntitySource, sourceLabel, type ChatSource, type EntityRevision, type EntitySource, type ModelSource } from '../types'

/** Historical evidence has its own read-only surface; it never edits the current issue. */
export function EvidenceDialog({ buildingId, source, onClose, onSource, onCurrent }: {
  buildingId: string; source: EntitySource | ModelSource; onClose: () => void
  onSource: (source: ChatSource) => void; onCurrent: (id: string) => void
}) {
  const [revision, setRevision] = useState<EntityRevision | null>(null)
  const [error, setError] = useState('')
  useEffect(() => {
    setRevision(null); setError('')
    if (!isEntitySource(source)) return
    const controller = new AbortController()
    if (source.buildingId !== buildingId) { setError('Källan tillhör en annan byggnad.'); return }
    api.getEntityRevision(buildingId, source.entityId, source.entityRevision, controller.signal).then(value => {
      if (!controller.signal.aborted) setRevision(value)
    }).catch(cause => { if (!controller.signal.aborted) setError(cause.message) })
    return () => controller.abort()
  }, [buildingId, source])
  const snapshot = revision?.snapshot
  return <Dialog title={isEntitySource(source) ? `Sparad anteckning · revision ${source.entityRevision}` : 'Sparad modellkälla'} onClose={onClose}>
    <div className="dialog-content evidence-snapshot" aria-label="Sparad källrevision">
      {error && <p className="inline-error" role="alert">{error}</p>}
      {isEntitySource(source) ? snapshot ? <>
        <p className="eyebrow">Skrivskyddad · {revision?.recordedAt ? new Date(revision.recordedAt).toLocaleString('sv-SE') : 'Sparad revision'}{revision?.operation === 'delete' ? ' · Borttagen' : ''}</p>
        <h2>{snapshot.title ?? source.title ?? 'Kommentar'}</h2>
        <p style={{ whiteSpace: 'pre-wrap' }}>{snapshot.description ?? snapshot.text ?? source.excerpt}</p>
        {snapshot.status && <p>Status i denna revision: {snapshot.status === 'resolved' ? 'Åtgärdat' : snapshot.status === 'in_progress' ? 'Pågår' : 'Öppet'}</p>}
        {(snapshot.sources ?? []).map((item, index) => <button className="inspector-source" key={index} onClick={() => onSource(item)}>{sourceLabel(item)}</button>)}
        {(snapshot.attachments ?? []).map(item => <a className="inspector-source" key={item.id} href={item.url ?? (item.versionId ? api.documentFileUrl(item.versionId) : undefined)} target="_blank" rel="noreferrer">{item.filename ?? 'Bilaga i sparad revision'}</a>)}
        {source.entityKind === 'issue' && <button className="text-button" onClick={() => onCurrent(source.entityId)}>Visa aktuell anteckning om den finns</button>}
      </> : !error && <p>Hämtar sparad revision…</p> : <>
        <h2>{source.title ?? source.filename ?? 'Modellkälla'}</h2>
        <p>{!source.indexGenerationId ? 'Konverteringsgeneration okänd. Utdraget är sparat; tidigare visningsgeometri kan inte styrkas.' : source.renderable === false ? 'Objektet finns i IFC-indexet men saknar konverterad visningsgeometri. Utdrag och exakt original visas här.' : 'Källan saknar en sparad visningspunkt. Utdrag och exakt original visas här.'}</p>
        <p style={{ whiteSpace: 'pre-wrap' }}>{source.excerpt ?? 'Inget sparat utdrag.'}</p>
        <a className="button" href={api.modelFileUrl(source.versionId)} target="_blank" rel="noreferrer">Öppna exakt IFC-original</a>
      </>}
    </div>
  </Dialog>
}
