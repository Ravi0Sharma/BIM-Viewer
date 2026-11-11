import { useCallback, useEffect, useRef, useState } from 'react'
import { ArrowUpRight, Check, Circle, FileText, MapPin, MessageCircle, Paperclip, Pencil, Plus, Save, X } from 'lucide-react'
import * as api from '../api'
import { enqueueIssue, flushOutbox, removeOutbox, type OutboxItem } from '../utils/issueOutbox'
import { IssueRechecks } from './IssueRechecks'
import { issueLocation, issueStatusLabel, sourceLabel, type Issue, type IssueDraft, type IssueLocation, type Model, type Source, type WorkspaceDocument } from '../types'

type Common = { documents: WorkspaceDocument[]; models?: Model[]; onSource: (source: Source) => void; onClose: () => void }
export function IssueInspector({ issue, documents, models = [], onSource, onClose, onEdit, onRestore, onRefresh }: Common & { issue: Issue; onEdit: () => void; onRestore: () => void; onRefresh?: () => Promise<void> }) {
  const location = issueLocation(issue)
  const sourceTitle = (source: Source) => sourceLabel(source, documents, models)
  const preview = issue.attachments.find(attachment => !['document', 'documentVersionReference'].includes(attachment.kind) && (attachment.mediaType?.startsWith('image/') || /\.(png|jpe?g|webp|gif)$/i.test(attachment.filename ?? '')))
  const materialCount = issue.sources.length + issue.attachments.length
  return <aside className="issue-inspector issue-comment-card" data-issue-id={issue.id} aria-label="Valt problem">
    <div className="inspector-heading">
      <span className="eyebrow"><span className="issue-comment-mark"><MessageCircle size={9} /></span>Kommentar</span>
      <span className={`status-pill ${issue.status}`}><Circle size={5} fill="currentColor" />{issueStatusLabel[issue.status]}</span>
      <button className="icon-button" aria-label="Stäng problem" onClick={onClose}><X size={12} /></button>
    </div>
    <h2>{issue.title}</h2>
    <div className="issue-comment-body">
      {preview && <a className="issue-comment-preview" href={preview.url ?? api.attachmentFileUrl(preview.id)} target="_blank" rel="noreferrer" aria-label={`Öppna ${preview.filename ?? 'bild'}`}><img src={preview.url ?? api.attachmentFileUrl(preview.id)} alt="" /></a>}
      <p className="issue-description">{issue.description || 'Ingen beskrivning.'}</p>
    </div>
    {location && <button className="restore-location" onClick={onRestore} title={location.kind === 'drawing' ? `Ritning · sida ${location.page}` : '3D-modell'}><MapPin size={11} />{issue.location ? 'Visa sparad plats' : 'Visa analysens plats'}<ArrowUpRight size={10} /></button>}
    {materialCount > 0 && <div className="inspector-section">
      <span className="eyebrow">Underlag <em>{materialCount}</em></span>
      {issue.sources.map((source, index) => <button className="inspector-source" key={index} onClick={() => onSource(source)}><FileText size={12} /><span>{sourceTitle(source)}</span><ArrowUpRight size={10} /></button>)}
      {issue.attachments.map(attachment => ['document', 'documentVersionReference'].includes(attachment.kind) && attachment.versionId ? <button key={attachment.id} className="inspector-source" onClick={() => { const document = documents.find(item => item.versions.some(version => version.id === attachment.versionId)); if (document) onSource({ documentId: document.id, versionId: attachment.versionId!, page: attachment.page ?? 1 }) }}><FileText size={12} /><span>{attachment.filename ?? 'Dokumentreferens'}</span><ArrowUpRight size={10} /></button> : <a className="inspector-source" key={attachment.id} href={attachment.url ?? api.attachmentFileUrl(attachment.id)} target="_blank" rel="noreferrer"><Paperclip size={12} /><span>{attachment.filename ?? 'Bilaga'}</span><ArrowUpRight size={10} /></a>)}
    </div>}
    <IssueRechecks key={issue.id} issue={issue} models={models} onSource={onSource} onRefresh={onRefresh} />
    <footer className="inspector-footer"><span title={`Revision ${issue.entityRevision}`}><Check size={10} />Sparat</span><button className="text-button" onClick={onEdit}><Pencil size={10} />Redigera</button></footer>
  </aside>
}

type EditorProps = Common & {
  outboxItem?: OutboxItem
  buildingId: string; initial: IssueDraft; initialFiles?: File[]; pickedLocation: IssueLocation | null; pickedCapture?: File | null; pickEpoch: number
  onDirtyChange: (dirty: boolean, save?: () => Promise<boolean>) => void
  onQueued: () => void; onPersisted: (issue: Issue) => Promise<void>; onDone: (issue: Issue) => void
}
export function IssueEditor({ buildingId, initial, initialFiles = [], documents, models = [], onSource, onClose, pickedLocation, pickedCapture, pickEpoch, onDirtyChange, onPersisted, onDone, onQueued, outboxItem }: EditorProps) {
  const [draft, setDraft] = useState(initial); const [files, setFiles] = useState<File[]>(initialFiles)
  const [busy, setBusy] = useState(false); const [error, setError] = useState(''); const [linkVersion, setLinkVersion] = useState('')
  const revision = useRef(initial.id ? 0 : 1); const cleanRevision = useRef(0); const [draftRevision, setDraftRevision] = useState(revision.current)
  const persisted = useRef<{ id?: string; entityRevision?: number }>({ id: initial.id, entityRevision: initial.entityRevision })
  const saving = useRef(false); const fileInput = useRef<HTMLInputElement>(null)
  const fileRequests = useRef(new WeakMap<File, string>(outboxItem?.files.map(item => [item.file, item.id])))
  const locationCapture = useRef<File | null>(outboxItem ? null : initialFiles[0] ?? null)
  const edit = useCallback((change: Partial<IssueDraft>) => { setDraft(previous => ({ ...previous, ...change })); revision.current++; setDraftRevision(revision.current) }, [])
  const locationEpoch = useRef(pickEpoch)
  useEffect(() => {
    if (pickEpoch !== locationEpoch.current && pickedLocation) {
      locationEpoch.current = pickEpoch; edit({ location: structuredClone(pickedLocation) })
      const previousCapture = locationCapture.current; locationCapture.current = pickedCapture ?? null
      setFiles(previous => [...previous.filter(file => file !== previousCapture), ...(pickedCapture ? [pickedCapture] : [])])
    }
  }, [pickEpoch, pickedLocation, pickedCapture, edit])
  const save = useCallback(async (): Promise<boolean> => {
    if (saving.current) return false
    if (!draft.title.trim()) { setError('Ange en rubrik för problemet.'); return false }
    if (!draft.location) { setError('Välj först en plats i modellen eller ritningen.'); return false }
    if (!initial.id) {
      saving.current = true; setBusy(true); setError('')
      const sentRevision = revision.current
      try {
        await enqueueIssue(buildingId, draft, files, outboxItem?.id)
        cleanRevision.current = sentRevision; setDraftRevision(revision.current)
        if (revision.current === sentRevision) { onDirtyChange(false); onQueued() }
        else setError('Den sparade versionen ligger i sändkön. Senare ändringar finns kvar här; öppna det skickade problemet för att ändra vidare.')
        void flushOutbox().catch(() => {})
        return revision.current === sentRevision
      } catch (cause) { setError((cause as Error).message); return false }
      finally { saving.current = false; setBusy(false) }
    }
    const sentRevision = revision.current
    const snapshot = structuredClone({ ...draft, ...persisted.current })
    const sentFiles = [...files]
    saving.current = true; setBusy(true); setError('')
    try {
      let issue = await api.saveIssue(buildingId, snapshot)
      persisted.current = { id: issue.id, entityRevision: issue.entityRevision }
      setDraft(previous => ({ ...previous, id: issue.id, entityRevision: issue.entityRevision }))
      for (const file of sentFiles) {
        let uploadRequestId = fileRequests.current.get(file)
        if (!uploadRequestId) { uploadRequestId = crypto.randomUUID(); fileRequests.current.set(file, uploadRequestId) }
        const attachment = await api.uploadAttachment(issue.id, file, uploadRequestId)
        issue = { ...issue, attachments: [...issue.attachments, attachment] }
        setFiles(previous => previous.filter(item => item !== file))
      }
      if (sentFiles.length) {
        issue = await api.getIssue(issue.id)
        persisted.current = { id: issue.id, entityRevision: issue.entityRevision }
        setDraft(previous => ({ ...previous, entityRevision: issue.entityRevision }))
      }
      await onPersisted(issue)
      if (revision.current === sentRevision) {
        if (outboxItem) await removeOutbox(outboxItem.id)
        cleanRevision.current = sentRevision; setDraftRevision(sentRevision); onDirtyChange(false)
        return true
      }
      return false
    } catch (error) { setError((error as Error).message); return false }
    finally { saving.current = false; setBusy(false) }
  }, [buildingId, draft, files, initial.id, onDirtyChange, onPersisted, onQueued, outboxItem])
  useEffect(() => { onDirtyChange(draftRevision !== cleanRevision.current || busy, save) }, [draftRevision, busy, save, onDirtyChange])
  useEffect(() => () => onDirtyChange(false), [onDirtyChange])
  const addFiles = (added: File[]) => { if (!added.length) return; setFiles(previous => [...previous, ...added.filter(file => !previous.some(item => item.name === file.name && item.size === file.size && item.lastModified === file.lastModified))]); revision.current++; setDraftRevision(revision.current) }
  const addSource = () => {
    const document = documents.find(item => item.versions.some(version => version.id === linkVersion)); if (!document) return
    if (draft.sources.some(source => 'page' in source && source.versionId === linkVersion && source.page === 1)) { setError('Den revisionen är redan kopplad.'); return }
    edit({ sources: [...draft.sources, { documentId: document.id, versionId: linkVersion, page: 1 }] }); setLinkVersion('')
  }
  return <aside className="issue-inspector issue-editor" aria-label={initial.id ? 'Redigera problem' : 'Nytt problem'}><div className="inspector-heading"><span className="eyebrow">{initial.id ? 'Redigera problem' : 'Registrera problem'}</span><button className="icon-button" aria-label="Stäng problemformulär" onClick={onClose}><X size={14} /></button></div><fieldset disabled={busy} style={{ display: 'contents' }}><label className="field-label">Rubrik<input autoFocus value={draft.title} onChange={event => edit({ title: event.target.value })} placeholder="Beskriv problemet kort" /></label><label className="field-label">Beskrivning<textarea value={draft.description} onChange={event => edit({ description: event.target.value })} placeholder="Vad har upptäckts och vad behöver göras?" rows={3} /></label><div className={`location-capture ${draft.location ? 'has-location' : ''}`}><MapPin size={14} /><div><strong>{draft.location ? 'Plats vald' : 'Välj en plats'}</strong><span>{draft.location?.kind === 'drawing' ? `Ritning · sida ${draft.location.page}` : draft.location?.kind === 'model' ? draft.location.objectId ? `Objekt ${draft.location.objectId}` : 'Punkt i 3D-modellen' : 'Klicka på en punkt i ritningen eller modellen.'}</span></div>{draft.location && <Check size={12} />}</div><label className="field-label horizontal">Status<select value={draft.status} onChange={event => edit({ status: event.target.value as Issue['status'] })}>{Object.entries(issueStatusLabel).map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label><div className="inspector-section"><div className="attachment-heading"><span className="eyebrow">Underlag</span><button className="text-button" onClick={() => fileInput.current?.click()}><Paperclip size={12} />Bifoga</button></div>{draft.sources.map((source, index) => { return <div className="draft-source" key={index}><button onClick={() => onSource(source)}><FileText size={12} /><span>{sourceLabel(source, documents, models)}</span></button><button className="icon-button" aria-label="Ta bort underlag" onClick={() => edit({ sources: draft.sources.filter((_, position) => position !== index) })}><X size={11} /></button></div> })}<div className="link-source"><select value={linkVersion} onChange={event => setLinkVersion(event.target.value)} aria-label="Välj dokumentrevision att koppla"><option value="">Koppla dokumentrevision…</option>{documents.map(document => <optgroup label={document.title} key={document.id}>{document.versions.map(version => <option key={version.id} value={version.id}>{version.revision} · {version.filename}</option>)}</optgroup>)}</select><button className="icon-button" disabled={!linkVersion} aria-label="Koppla underlag" onClick={addSource}><Plus size={14} /></button></div><input type="file" multiple hidden ref={fileInput} onChange={event => { addFiles(Array.from(event.target.files ?? [])); event.target.value = '' }} />{files.map((file, index) => <div className="pending-file" key={`${file.name}-${index}`}><Paperclip size={12} /><span>{file.name}</span><button className="icon-button" aria-label={`Ta bort ${file.name}`} onClick={() => { setFiles(previous => previous.filter(item => item !== file)); revision.current++; setDraftRevision(revision.current) }}><X size={11} /></button></div>)}{!files.length && <p className="empty-inline">Bilder och dokument kan bifogas.</p>}</div>{error && <div className="inline-error" role="alert">{error}</div>}<footer className="issue-editor-footer"><span className="save-state">{busy ? 'Sparar…' : draftRevision === cleanRevision.current ? 'Sparat' : 'Osparade ändringar'}</span><button className="button primary" disabled={busy} onClick={async () => { if (await save() && initial.id) { const result = await api.getWorkspace(buildingId).catch(() => null); const issue = result?.issues.find(item => item.id === persisted.current.id); if (issue) onDone(issue) } }}><Save size={12} />{busy ? 'Sparar…' : 'Spara problem'}</button></footer></fieldset></aside>
}
