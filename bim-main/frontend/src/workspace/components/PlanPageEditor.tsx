import { useEffect, useRef, useState } from 'react'
import { ArrowUpRight, X } from 'lucide-react'
import * as api from '../api'
import { publishedVersion } from '../utils/buildingContent'
import type { PlanPageLink, Workspace, WorkspaceDocument } from '../types'

type Props = {
  workspace: Workspace
  document: WorkspaceDocument
  initialVersionId?: string
  initialPage?: number
  onDocument: (document: WorkspaceDocument, versionId: string, page?: number) => void
  onDirtyChange: (dirty: boolean, save?: () => Promise<boolean>) => void
  onBusyChange: (busy: boolean) => void
  onChanged?: (buildingId: string) => Promise<void> | void
  onClose: () => void
}

const sameLevels = (left: string[], right: string[]) => left.length === right.length && [...left].sort().every((id, index) => id === [...right].sort()[index])

export function PlanPageEditor({ workspace, document: file, initialVersionId, initialPage = 1, onDocument, onDirtyChange, onBusyChange, onChanged, onClose }: Props) {
  const initialVersion = initialVersionId ?? publishedVersion(file)?.id ?? file.versions.filter(version => version.status === 'ready').at(-1)?.id ?? ''
  const initialHead = file.planPages?.find(link => link.versionId === initialVersion && link.page === initialPage) ?? null
  const [versionId, setVersionId] = useState(initialVersion)
  const [pageText, setPageText] = useState(String(initialPage))
  const [baseline, setBaseline] = useState<PlanPageLink | null>(initialHead)
  const [levelIds, setLevelIds] = useState(initialHead?.levelIds ?? [])
  const [isPlan, setIsPlan] = useState(initialHead?.confirmed ?? true)
  const [confirmed, setConfirmed] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [conflict, setConflict] = useState<{ loaded: boolean; head: PlanPageLink | null } | null>(null)
  const mounted = useRef(true)
  const saving = useRef(false)
  const page = Number(pageText)
  const version = file.versions.find(item => item.id === versionId)
  const validPage = Boolean(version?.status === 'ready' && Number.isInteger(page) && page >= 1 && page <= version.pageCount)
  const dirty = Boolean(conflict) || confirmed || isPlan !== (baseline?.confirmed ?? true) || !sameLevels(levelIds, baseline?.levelIds ?? [])
  const validLevels = levelIds.length > 0 && levelIds.every(id => workspace.levels.some(level => level.id === id))
  const levelNames = (ids: string[]) => ids.map(id => workspace.levels.find(level => level.id === id)?.name ?? 'Okänd våning').join(', ')

  function reset(head: PlanPageLink | null) {
    setBaseline(head); setLevelIds(head?.levelIds ?? []); setIsPlan(head?.confirmed ?? true)
    setConfirmed(false); setConflict(null); setError(''); setNotice('')
  }

  // A background workspace refresh may update a clean form, never an unsaved draft.
  useEffect(() => {
    const head = file.planPages?.find(link => link.versionId === versionId && link.page === page) ?? null
    if (!dirty && !busy && (head?.entityRevision ?? 0) > (baseline?.entityRevision ?? 0)) reset(head)
  }, [file.planPages, versionId, page, dirty, busy, baseline?.entityRevision])

  useEffect(() => {
    mounted.current = true
    return () => { mounted.current = false; onDirtyChange(false); onBusyChange(false) }
  }, [onDirtyChange, onBusyChange])

  async function loadConflict() {
    try {
      const head = await api.getPlanPage(workspace.building.id, file.id, versionId, page)
      if (mounted.current) setConflict({ loaded: true, head })
    } catch (cause) { if (mounted.current) setError(`Kunde inte läsa aktuell koppling. ${(cause as Error).message}`) }
  }

  async function save(): Promise<boolean> {
    if (saving.current) return false
    if (!validPage || !confirmed || conflict || (isPlan ? !validLevels : !baseline?.confirmed)) {
      setError(conflict ? 'Granska den aktuella kopplingen innan du försöker spara igen.' : 'Välj en giltig sida och våning, och bekräfta att du har granskat sidan.'); return false
    }
    saving.current = true; setBusy(true); onBusyChange(true); setError(''); setNotice('')
    const buildingId = workspace.building.id
    try {
      const head = isPlan
        ? await api.savePlanPage(buildingId, file.id, versionId, page, { levelIds, confirmed: true, entityRevision: baseline?.entityRevision ?? 0 })
        : await api.removePlanPage(buildingId, file.id, versionId, page, baseline!.entityRevision)
      if (!mounted.current) return false
      reset(head); onDirtyChange(false); setNotice(head.confirmed ? 'Sidkopplingen är sparad.' : 'Planritningskopplingen är borttagen. Historiken är bevarad.')
      try { await onChanged?.(buildingId) }
      catch (cause) { if (mounted.current) setError(`Ändringen är sparad, men översikten kunde inte uppdateras. ${(cause as Error).message}`) }
      return true
    } catch (cause) {
      if (!mounted.current) return false
      setError((cause as Error).message)
      if (cause instanceof api.ApiError && cause.status === 409) {
        setConflict({ loaded: false, head: null }); setConfirmed(false)
        await loadConflict()
      }
      return false
    } finally {
      saving.current = false
      if (mounted.current) { setBusy(false); onBusyChange(false) }
    }
  }

  useEffect(() => { onDirtyChange(dirty, save) })

  function changeTarget(nextVersion: string, nextPage: string) {
    setVersionId(nextVersion); setPageText(nextPage)
    reset(file.planPages?.find(link => link.versionId === nextVersion && link.page === Number(nextPage)) ?? null)
  }

  return <section className="plan-page-editor" aria-label="Koppla planritningssida" tabIndex={-1}>
    <header><div><h2>Koppla planritningssida</h2><p>{file.title} · {workspace.building.name}</p></div><button type="button" aria-label="Stäng sidkoppling" disabled={dirty || busy} onClick={onClose}><X size={18} /></button></header>
    <p>Välj exakt PDF-revision och sida. Granska sidan och ange vilka registrerade våningar den visar. Filtypen ändras inte.</p>
    <form onSubmit={event => { event.preventDefault(); void save() }}>
      <div className="plan-page-target">
        <label>PDF-revision<select aria-label="PDF-revision för sidkoppling" value={versionId} disabled={dirty || busy} onChange={event => changeTarget(event.target.value, '1')}>
          {!versionId && <option value="">Ingen öppningsbar revision</option>}
          {file.versions.filter(item => item.status === 'ready').map(item => <option key={item.id} value={item.id}>Rev. {item.revision}{item.id === file.currentVersionId ? ' · aktuell' : ' · historisk'} · {item.filename}</option>)}
        </select></label>
        <label>PDF-sida<input aria-label="PDF-sida för sidkoppling" type="number" min={1} max={version?.pageCount ?? 1} step={1} value={pageText} disabled={dirty || busy || !version} onChange={event => changeTarget(versionId, event.target.value)} /><small>Av {version?.pageCount ?? 0} sidor</small></label>
        <button className="button" type="button" disabled={!validPage || busy} onClick={() => onDocument(file, versionId, page)}>Öppna vald PDF-sida<ArrowUpRight size={14} /></button>
      </div>
      {version && version.id !== file.currentVersionId && <p className="plan-page-warning">Historisk PDF-revision. Kopplingen visas i historiken och gäller inte den aktuella revisionen.</p>}
      {dirty && <p>Spara eller kassera ändringarna innan du väljer en annan revision eller sida.</p>}
      <fieldset disabled={!validPage || busy}>
        <legend>Klassning av sidan</legend>
        <label className="plan-page-choice"><input type="radio" name={`plan-class-${file.id}`} checked={isPlan} onChange={() => { setIsPlan(true); setConfirmed(false); setNotice('') }} />Sidan är en planritning</label>
        {baseline?.confirmed && <label className="plan-page-choice"><input type="radio" name={`plan-class-${file.id}`} checked={!isPlan} onChange={() => { setIsPlan(false); setConfirmed(false); setNotice('') }} />Ta bort planritningskopplingen</label>}
      </fieldset>
      {isPlan && <fieldset disabled={!validPage || busy}>
        <legend>Våningar som sidan visar</legend>
        {workspace.levels.length ? <div className="plan-page-levels">{workspace.levels.map(level => <label key={level.id} className="plan-page-choice"><input type="checkbox" checked={levelIds.includes(level.id)} onChange={event => { setLevelIds(event.target.checked ? [...levelIds, level.id] : levelIds.filter(id => id !== level.id)); setConfirmed(false); setNotice('') }} />{level.name}</label>)}</div> : <p>Inga registrerade våningsplan. En koppling kan sparas först när byggnaden har registrerade våningar.</p>}
        <p>Välj en eller flera våningar. Detta kopplar inte till modellens IFC-våningar.</p>
      </fieldset>}
      {conflict && <div className="plan-page-conflict" role="alert"><strong>Kopplingen har ändrats. Ditt utkast finns kvar.</strong>{conflict.loaded ? <><p>Aktuellt sparat läge: {conflict.head?.confirmed ? `planritning för ${levelNames(conflict.head.levelIds)}` : 'ingen bekräftad planritningskoppling'} (metadatarevision {conflict.head?.entityRevision ?? 0}).</p><button className="button" type="button" disabled={busy} onClick={() => { setBaseline(conflict.head); setConflict(null); setConfirmed(false); setError(''); setNotice('Dina val är kvar. Granska sidan och bekräfta igen före sparning.') }}>Jag har granskat aktuell koppling</button></> : <button className="button" type="button" disabled={busy} onClick={() => void loadConflict()}>Läs aktuell koppling igen</button>}</div>}
      <label className="plan-page-choice plan-page-confirm"><input type="checkbox" checked={confirmed} disabled={!validPage || busy || Boolean(conflict) || (isPlan && !validLevels)} onChange={event => setConfirmed(event.target.checked)} />{isPlan ? `Jag har granskat revision ${version?.revision ?? '–'}, sida ${validPage ? page : '–'}, och bekräftar valda våningar.` : `Jag bekräftar att planritningskopplingen för revision ${version?.revision ?? '–'}, sida ${page}, ska tas bort.`}</label>
      {error && <p className="inline-error" role="alert">{error}</p>}{notice && <p role="status">{notice}</p>}
      <footer><button className="button" type="button" disabled={!dirty || busy} onClick={() => { reset(baseline); onDirtyChange(false) }}>Kassera ändringar</button><button className="button primary" disabled={busy || !validPage || !confirmed || Boolean(conflict) || (isPlan ? !validLevels : !baseline?.confirmed)}>{busy ? 'Sparar…' : isPlan ? 'Spara sidkoppling' : 'Ta bort sidkoppling'}</button></footer>
    </form>
  </section>
}
