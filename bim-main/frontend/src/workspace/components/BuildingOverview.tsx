import { useCallback, useEffect, useState } from 'react'
import { ArrowLeft, ArrowUpRight, Box, Building2, ChevronDown, ChevronRight, FileText, FolderOpen, Layers, Plus, Search, Upload } from 'lucide-react'
import type { Model, Workspace, WorkspaceDocument } from '../types'
import { buildingContentGroups, confirmedPlanPages, matchesContentLevel, contentSearch, latestVersion, publishedVersion, UNLINKED_LEVEL, versionStatus, type ContentVersion } from '../utils/buildingContent'
import { PlanPageEditor } from './PlanPageEditor'
import '../styles/BuildingOverview.css'

type Props = {
  workspace: Workspace
  active?: boolean
  onDirtyChange: (dirty: boolean, save?: () => Promise<boolean>) => void
  onPlanPagesChanged?: (buildingId: string) => Promise<void> | void
  onDocument: (document: WorkspaceDocument, versionId: string, page?: number) => void
  onModel: (model: Model, versionId: string, generationId?: string) => void
  onUpload: (kind?: 'model' | 'drawing' | 'document', levelId?: string) => void
  onBack: () => void
  onJobs: () => void
}
type FileItem = { kind: 'model'; file: Model } | { kind: 'drawing' | 'document'; file: WorkspaceDocument }

export function BuildingOverview(props: Props) {
  const { workspace } = props
  const [editingId, setEditingId] = useState('')
  const [editorDirty, setEditorDirty] = useState(false)
  const [editorBusy, setEditorBusy] = useState(false)
  const reportDirty = useCallback((dirty: boolean, save?: () => Promise<boolean>) => { setEditorDirty(dirty); props.onDirtyChange(dirty, save) }, [props.onDirtyChange])
  const editing = workspace.documents.find(file => file.id === editingId)
  useEffect(() => { if (editingId) document.querySelector<HTMLElement>('.plan-page-editor')?.focus() }, [editingId])
  const [query, setQuery] = useState('')
  const [levelId, setLevelId] = useState('')
  useEffect(() => { setQuery(''); setLevelId('') }, [workspace.building.id])
  const groups = buildingContentGroups(workspace, query, levelId)
  const total = workspace.models.length + workspace.documents.length
  const shown = groups.models.length + groups.drawings.length + groups.documents.length
  const filtered = Boolean(query.trim() || levelId)
  const uploadLevel = levelId && levelId !== UNLINKED_LEVEL ? levelId : undefined
  const clearFilters = () => { setQuery(''); setLevelId('') }
  const groupData = [
    { key: 'model', title: 'BIM-filer', files: groups.models.map(file => ({ kind: 'model', file }) as FileItem), total: workspace.models.length, empty: 'Inga BIM-filer registrerade', add: 'Lägg till BIM-fil', icon: Box },
    { key: 'drawing', title: 'Ritningar', files: groups.drawings.map(file => ({ kind: 'drawing', file }) as FileItem), total: workspace.documents.filter(file => file.kind === 'drawing').length, empty: 'Inga registrerade ritningar', add: 'Lägg till ritning', icon: FileText },
    { key: 'document', title: 'Övriga underlag', files: groups.documents.map(file => ({ kind: 'document', file }) as FileItem), total: workspace.documents.filter(file => file.kind !== 'drawing').length, empty: 'Inga övriga underlag registrerade', add: 'Lägg till underlag', icon: FolderOpen },
  ] as const
  return <main hidden={props.active === false} className="building-overview" aria-label="Byggnadsöversikt">
    <header className="building-overview-header">
      <div><div className="building-overview-eyebrow"><Building2 size={15} />Byggnadsöversikt</div><h1 id="building-overview-heading" tabIndex={-1}>{workspace.building.name}</h1><p>Modeller, ritningar och dokument för denna byggnad.</p></div>
      <div className="building-overview-actions"><button className="button" onClick={props.onBack}><ArrowLeft size={15} />Till arbetsytan</button><button className="button primary" onClick={() => props.onUpload(undefined, uploadLevel)}><Upload size={15} />Ladda upp underlag</button></div>
    </header>
    {editing && <PlanPageEditor key={editing.id} workspace={workspace} document={editing} onDocument={props.onDocument} onDirtyChange={reportDirty} onBusyChange={setEditorBusy} onChanged={props.onPlanPagesChanged} onClose={() => setEditingId('')} />}
    <div className="building-overview-register">
      <aside className="building-overview-levels" aria-label="Registrerade våningsplan">
        <h2><Layers size={16} />Våningsplan</h2>
        <label htmlFor="overview-level">Våningskoppling</label>
        <div className="building-overview-level-select">
          <select id="overview-level" aria-label="Våningskoppling i översikt" value={levelId} onChange={event => setLevelId(event.target.value)}>
            <option value="">Alla underlag</option>
            {workspace.levels.map(level => <option key={level.id} value={level.id}>{level.name}</option>)}
            <option value={UNLINKED_LEVEL}>Utan våningskoppling</option>
          </select>
          <ChevronDown size={16} aria-hidden="true" />
        </div>
        {workspace.levels.length > 0 && <ul>{workspace.levels.map(level => <li key={level.id}><button aria-pressed={levelId === level.id} onClick={() => setLevelId(levelId === level.id ? '' : level.id)}><Layers size={13} /><span>{level.name}</span><span className="building-overview-level-count">{[...workspace.documents, ...workspace.models].filter(file => matchesContentLevel(file, level.id)).length}</span></button></li>)}</ul>}
        <button className="building-overview-jobs" onClick={props.onJobs}>Visa byggnadens jobb<ArrowUpRight size={14} /></button>
      </aside>
      <div className="building-overview-content"><div className="building-overview-toolbar"><label className="building-overview-search"><Search size={17} /><input aria-label="Sök i byggnadens filer" placeholder="Sök filnamn eller underlag…" value={query} onChange={event => setQuery(event.target.value)} /></label><div className="building-overview-result" role="status">{filtered ? `${shown} av ${total} filer` : `${total} registrerade filer`}</div>{filtered && <button className="text-button" onClick={clearFilters}>Rensa filter</button>}</div>
        <div className="building-overview-groups">{groupData.map(group => <section key={group.key} className={`building-overview-group building-overview-group-${group.key}`} aria-label={group.title}><header><h2><group.icon size={18} />{group.title}<span>{filtered ? `${group.files.length}/${group.total}` : group.total}</span></h2><button className="building-overview-add" aria-label={group.add} onClick={() => props.onUpload(group.key, uploadLevel)}><Plus size={15} /><span>{group.add}</span></button></header>{group.files.length ? <div className="building-overview-file-list">{group.files.map(item => <OverviewFile key={`${workspace.building.id}:${item.kind}:${item.file.id}`} item={item} workspace={workspace} query={query} onDocument={props.onDocument} onModel={props.onModel} editDisabled={editorDirty || editorBusy} onEdit={setEditingId} />)}</div> : <div className="building-overview-empty"><group.icon size={24} strokeWidth={1.3} /><p>{group.total ? 'Inga filer matchar urvalet.' : group.empty}</p>{group.total ? <button className="text-button" onClick={clearFilters}>Rensa filter</button> : <button className="text-button" onClick={() => props.onUpload(group.key, uploadLevel)}>{group.add}<ArrowUpRight size={13} /></button>}</div>}</section>)}</div>
        <p className="building-overview-register-note">Ritningar visas efter registrerad filtyp. En ritning är inte alltid en planritning.</p>
      </div>
    </div>
  </main>
}

function OverviewFile({ item, workspace, query, onDocument, onModel, onEdit, editDisabled }: { onEdit: (id: string) => void; editDisabled: boolean; item: FileItem; workspace: Workspace; query: string; onDocument: Props['onDocument']; onModel: Props['onModel'] }) {
  const { file } = item
  const [expanded, setExpanded] = useState(false)
  const current = publishedVersion<ContentVersion>(file)
  const latest = latestVersion<ContentVersion>(file)
  const search = contentSearch<ContentVersion>(file, query)
  const historicalMatches = search.matchingVersions.filter(version => version.id !== current?.id)
  const level = workspace.levels.find(level => level.id === file.levelId)
  const levelLabel = !file.levelId ? 'Utan våningskoppling' : level?.name ?? 'Okänd våningskoppling'
  const type = item.kind === 'model' ? 'IFC' : item.file.kind === 'report' ? 'Rapport' : item.file.kind === 'drawing' ? 'Ritning' : 'Dokument'
  const open = (version: ContentVersion) => {
    if (item.kind === 'model') onModel(item.file, version.id, version.indexGenerationId ?? undefined)
    else onDocument(item.file, version.id, 1)
  }
  const latestStatus = versionStatus(latest)
  const currentStatus = versionStatus(current)
  const history = [...file.versions].reverse()
  return <article className="building-overview-file" aria-label={file.title}>
    <div className="building-overview-file-main"><span className={`building-overview-file-icon ${item.kind === 'model' ? 'model' : ''}`}>{item.kind === 'model' ? <Box size={19} /> : <FileText size={19} />}</span><div className="building-overview-file-info"><h3>{file.title}</h3><p>{[type, file.discipline, levelLabel].filter(Boolean).join(' · ')}</p><div className="building-overview-file-status">{current ? <><span>Aktuell revision {current.revision}</span><span className={`building-overview-status ${currentStatus.tone}`}>{currentStatus.label}</span></> : <span>Ingen aktuell öppningsbar revision</span>}</div>{latest && latest.id !== current?.id && <p className={`building-overview-latest ${latestStatus.tone}`}>Senaste version: {latest.revision} · {latestStatus.label}</p>}</div><button className="building-overview-open" disabled={!current} aria-label={`Öppna ${file.title}${item.kind === 'model' ? ' i 3D' : ''}`} onClick={() => { if (current) open(current) }}>{item.kind === 'model' ? 'Öppna i 3D' : 'Öppna'}<ArrowUpRight size={14} /></button></div>
    {item.kind !== 'model' && <div className="plan-page-links"><button className="text-button" disabled={editDisabled || !file.versions.some(version => version.status === 'ready')} onClick={() => onEdit(file.id)}>Koppla planritning</button>{confirmedPlanPages(item.file).map(link => <div key={link.id}><span>{link.versionId === current?.id ? 'Bekräftad planritning' : 'Historisk planritning'} · Rev. {file.versions.find(version => version.id === link.versionId)?.revision} · Sida {link.page} · {link.levelIds.map(id => workspace.levels.find(level => level.id === id)?.name ?? 'Okänd våning').join(', ')}</span><button className="text-button" onClick={() => onDocument(item.file, link.versionId, link.page)}>Öppna plansida {link.page}</button></div>)}</div>}
    {!expanded && historicalMatches.length > 0 && <div className="building-overview-matches">{historicalMatches.map(version => <div key={version.id}><span>Träff i revision {version.revision}<small>{version.filename}</small></span>{version.status === 'ready' ? <button onClick={() => open(version)} aria-label={`Öppna ${file.title} revision ${version.revision}${item.kind === 'model' ? ' i 3D' : ''}`}>Öppna träff<ArrowUpRight size={13} /></button> : <span className={`building-overview-status ${versionStatus(version).tone}`}>{versionStatus(version).label}</span>}</div>)}</div>}
    {history.length > 0 && <><button className="building-overview-history-toggle" aria-label={`${expanded ? 'Dölj' : 'Visa'} revisioner för ${file.title}`} aria-expanded={expanded} onClick={() => setExpanded(!expanded)}>{expanded ? <ChevronDown size={13} /> : <ChevronRight size={13} />}{history.length} {history.length === 1 ? 'revision' : 'revisioner'}</button>{expanded && <ul className="building-overview-history">{history.map(version => { const status = versionStatus(version); return <li key={version.id}><div><strong>Rev. {version.revision}{version.id === current?.id ? ' · aktuell' : ''}</strong><span>{version.filename}</span><span className={`building-overview-status ${status.tone}`}>{status.label}</span></div>{version.status === 'ready' && <button onClick={() => open(version)} aria-label={`Öppna ${file.title} revision ${version.revision}${item.kind === 'model' ? ' i 3D' : ''}`}>Öppna<ArrowUpRight size={13} /></button>}</li> })}</ul>}</>}
  </article>
}
