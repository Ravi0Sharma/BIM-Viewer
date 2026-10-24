import { useEffect, useState } from 'react'
import { Dialog } from './Dialogs'
import * as api from '../api'
import type { VisualContext, VisualSource } from '../types'

export function VisualEvidenceDialog({ source, onClose }: { source: VisualSource; onClose: () => void }) {
  const [context, setContext] = useState<VisualContext | null>(null)
  const [error, setError] = useState('')
  useEffect(() => {
    const controller = new AbortController(); setContext(null); setError('')
    api.getVisualContext(source.visualContextId, controller.signal).then(setContext).catch(cause => { if (!controller.signal.aborted) setError(cause.message) })
    return () => controller.abort()
  }, [source.visualContextId])
  return <Dialog title={source.title ?? 'Fryst vybild'} onClose={onClose}><div className="dialog-content visual-evidence">
    {error && <p role="alert" className="inline-error">{error}</p>}
    {context ? <><p>Fryst {new Date(context.capturedAt).toLocaleString('sv-SE')}{context.drawing ? ` · sida ${context.drawing.page} · ${context.drawing.rotation}° · hela sidan` : ' · modellvy'}. Bilden visar vyn vid frågan. Anteckningsmarkörer ingår inte.</p><img src={api.visualContextImageUrl(context.id)} alt={source.title ?? 'Sparad bild som skickades med frågan'} onError={() => setError('Den sparade bilden kunde inte hämtas. Försök öppna källan igen.')} /><details><summary>Bildens underlag</summary><p>{context.image.width} × {context.image.height} px</p><p>Capture: {context.captureId}</p><p>SHA-256: {context.image.sha256}</p>{context.models.map(model => <p key={model.versionId}>Modellrevision: {model.versionId} · generation {model.indexGenerationId}</p>)}{context.drawing && <p>Dokumentrevision: {context.drawing.versionId}</p>}</details></> : !error && <p>Hämtar sparad bild…</p>}
  </div></Dialog>
}
