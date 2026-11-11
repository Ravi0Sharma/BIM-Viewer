import { useEffect, useState } from 'react'
import { Box, Check, ChevronDown, ChevronRight, Circle, FileText, Layers, LoaderCircle, Plus, Search, Upload, X } from 'lucide-react'
import { contentSearch, latestVersion, matchesContentLevel, publishedVersion, UNLINKED_LEVEL, versionStatus, type ContentVersion } from '../utils/buildingContent'
import { issueStatusLabel, type Issue, type Model, type Workspace, type WorkspaceDocument } from '../types'

type Props = {
  workspace: Workspace; activeVersionId?: string; selectedIssueId: string | null
  visibleModelIds: string[]; onToggleModel: (id: string) => void; onOpenModel: () => void
  onOpenModelVersion?: (modelId: string, versionId: string, indexGenerationId: string) => void
  onDocument: (document: WorkspaceDocument, versionId?: string) => void; onIssue: (issue: Issue) => void
  onUpload: (document?: WorkspaceDocument, model?: boolean, initialKind?: WorkspaceDocument['kind'], initialLevelId?: string) => void; onClose: () => void
  initialTab?: 'documents' | 'issues' | 'jobs'
  levelId: string; discipline: string; onLevel: (id: string) => void; onDiscipline: (value: string) => void
  onProcessJobs: () => void; processing: boolean; onReview: () => void; devEndpoints: boolean; onJobAction: (id:string, action:'retry'|'cancel') => void
}
export function LibraryPanel(props: Props) {
  const { workspace } = props
  const [tab, setTab] = useState<'documents' | 'issues' | 'jobs'>(props.initialTab ?? 'documents')
  const [query, setQuery] = useState(''); const [expanded, setExpanded] = useState<string[]>([])
  const [unlinkedOnly, setUnlinkedOnly] = useState(false)
  useEffect(() => { setTab(props.initialTab ?? 'documents') }, [props.initialTab])
  useEffect(() => { setQuery(''); setExpanded([]); setUnlinkedOnly(false) }, [workspace.building.id])
  useEffect(() => { if (props.levelId) setUnlinkedOnly(false) }, [props.levelId])
  const registerLevelId = unlinkedOnly && !props.levelId ? UNLINKED_LEVEL : props.levelId
  const selectLevel = (id: string) => { setUnlinkedOnly(id === UNLINKED_LEVEL); props.onLevel(id === UNLINKED_LEVEL ? '' : id) }
  const disciplines = [...new Set([...workspace.documents, ...workspace.models].map(item => item.discipline).filter(Boolean))]
  const matches = (file: WorkspaceDocument | Model) => contentSearch<ContentVersion>(file, query).matches && matchesContentLevel(file, registerLevelId) && (!props.discipline || file.discipline === props.discipline)
  const documents = workspace.documents.filter(matches)
  const models = workspace.models.filter(matches)
  const issues = workspace.issues.filter(issue => !query || `${issue.title} ${issue.description}`.toLocaleLowerCase('sv').includes(query.toLocaleLowerCase('sv')))
  const activeJobs = workspace.jobs.filter(job => ['queued', 'running', 'pending'].includes(job.status))
  const initialLevelId = workspace.levels.some(level => level.id === props.levelId) ? props.levelId : ''
  const fileStatus = (file: WorkspaceDocument | Model) => {
    const current = publishedVersion<ContentVersion>(file); const latest = latestVersion<ContentVersion>(file)
    return <p className="library-note library-file-status">
      {current ? <>Rev. {current.revision} · {versionStatus(current).label}</> : 'Ingen aktuell revision'}
      {latest && latest.id !== current?.id && <><br />Senaste {latest.revision} · {versionStatus(latest).label}</>}
    </p>
  }
  const documentRows = (items: WorkspaceDocument[]) => items.map(document => {
    const current = publishedVersion(document); const isExpanded = expanded.includes(document.id)
    const search = contentSearch(document, query)
    const historicalMatches = query.trim() && !search.titleMatch ? search.matchingVersions.filter(version => version.id !== current?.id) : []
    return <div className="document-library-item" key={document.id}>
      <div className={`document-library-row ${document.versions.some(version => version.id === props.activeVersionId) ? 'selected' : ''}`}>
        <button className="version-disclosure" onClick={() => setExpanded(previous => isExpanded ? previous.filter(id => id !== document.id) : [...previous, document.id])} aria-label={`${isExpanded ? 'Dölj' : 'Visa'} revisioner för ${document.title}`} aria-expanded={isExpanded}>{isExpanded ? <ChevronDown size={12} /> : <ChevronRight size={12} />}</button>
        <button className="document-open" disabled={!current} onClick={() => current && props.onDocument(document, current.id)}><FileText size={15} /><span><strong>{document.title}</strong><small>{document.kind === 'report' ? 'Rapport' : document.kind === 'drawing' ? 'Ritning' : 'Dokument'}{document.discipline ? ` · ${document.discipline}` : ''}</small><small>{document.levelId ? workspace.levels.find(level => level.id === document.levelId)?.name ?? 'Okänd våningskoppling' : 'Utan våningskoppling'}</small></span></button>
      </div>
      {fileStatus(document)}
      {!isExpanded && historicalMatches.length > 0 && <div className="document-versions">{historicalMatches.map(version => <button key={version.id} disabled={version.status !== 'ready'} onClick={() => props.onDocument(document, version.id)}><span>Träff i rev. {version.revision} · {versionStatus(version).label}</span></button>)}</div>}
      {isExpanded && <div className="document-versions">{document.versions.map(version => <button className={props.activeVersionId === version.id ? 'selected' : ''} key={version.id} disabled={version.status !== 'ready'} onClick={() => props.onDocument(document, version.id)}><span className="revision-label">{version.revision}{historicalMatches.some(match => match.id === version.id) ? ' · Sökträff' : ''}</span><span>{version.status === 'ready' ? `${version.pageCount} sidor` : versionStatus(version).label}</span>{version.id === current?.id && <Check size={11} />}</button>)}<button className="new-version" onClick={() => props.onUpload(document)}><Upload size={11} />Ny revision</button></div>}
    </div>
  })
  const modelRows = models.map(model => {
    const current = publishedVersion(model); const search = contentSearch(model, query)
    const historicalMatches = query.trim() && !search.titleMatch ? search.matchingVersions.filter(version => version.id !== current?.id) : []
    return <div className="model-library-item" key={model.id}>
      <div className="model-library-row"><label><input type="checkbox" checked={props.visibleModelIds.includes(model.id)} disabled={!current} aria-label={`Visa ${model.name ?? model.title} i samordnad vy`} onChange={() => props.onToggleModel(model.id)} /><span className={`discipline-dot discipline-${model.discipline.toLowerCase()}`} /><span title={model.name ?? model.title}>{model.name ?? model.title}</span></label>{props.onOpenModelVersion && <button className="text-button" disabled={!current?.indexGenerationId} onClick={() => current?.indexGenerationId && props.onOpenModelVersion?.(model.id, current.id, current.indexGenerationId)}>Öppna</button>}</div>
      {fileStatus(model)}
      {historicalMatches.length > 0 && <div className="document-versions">{historicalMatches.map(version => <button key={version.id} disabled={version.status !== 'ready' || !version.indexGenerationId || !props.onOpenModelVersion} onClick={() => version.indexGenerationId && props.onOpenModelVersion?.(model.id, version.id, version.indexGenerationId)}><span>Träff i rev. {version.revision} · {versionStatus(version).label}</span></button>)}</div>}
    </div>
  })
  return <aside className="library-panel" aria-label="Project content">
    <header className="library-header"><span><Layers size={15} /><strong>Project content</strong></span><button className="icon-button" aria-label="Collapse project content" onClick={props.onClose}><X size={14} /></button></header>
    <div className="library-tabs" role="tablist"><button role="tab" aria-selected={tab === 'documents'} className={tab === 'documents' ? 'active' : ''} onClick={() => setTab('documents')}>Underlag</button><button role="tab" aria-selected={tab === 'issues'} className={tab === 'issues' ? 'active' : ''} onClick={() => setTab('issues')}>Problem <span>{workspace.issues.length}</span></button><button role="tab" aria-selected={tab === 'jobs'} className={tab === 'jobs' ? 'active' : ''} onClick={() => setTab('jobs')}>Jobb {activeJobs.length > 0 && <span>{activeJobs.length}</span>}</button></div>
    <label className="search-field"><Search size={13} /><input value={query} onChange={event => setQuery(event.target.value)} placeholder={tab === 'issues' ? 'Sök problem…' : 'Sök underlag…'} aria-label="Sök i projektinnehåll" /></label>
    {tab === 'documents' && <>
      <div className="library-filters">{workspace.levels.length > 0 && <label className="library-level-filter"><span>Filtrera underlag per våning</span><select value={registerLevelId} onChange={event => selectLevel(event.target.value)} aria-label="Filtrera underlag per våning"><option value="">Alla våningsplan</option><option value={UNLINKED_LEVEL}>Utan våningskoppling</option>{workspace.levels.map(level => <option key={level.id} value={level.id}>{level.name}</option>)}</select></label>}<select value={props.discipline} onChange={event => props.onDiscipline(event.target.value)} aria-label="Disciplin"><option value="">Alla discipliner</option>{disciplines.map(value => <option key={value} value={value}>{value}</option>)}</select></div>
      <div className="library-scroll">
        <div className="library-section-heading"><span>BIM-filer <em>{models.length}/{workspace.models.length}</em></span><button className="icon-button" onClick={() => props.onUpload(undefined, true)} title="Ladda upp BIM-modell" aria-label="Ladda upp BIM-modell"><Plus size={13} /></button></div>
        <button className="model-overview-row" onClick={props.onOpenModel}><Box size={16} /><span>Samordnad 3D-vy</span><ChevronRight size={12} /></button>
        {modelRows}
        {!models.length && <p className="library-note">{workspace.models.length ? 'Inga BIM-filer matchar filtret.' : 'Inga BIM-filer ännu. Ladda upp IFC för att visa modellen.'}</p>}
        <div className="library-section-heading"><span>Ritningar <em>{documents.filter(document => document.kind === 'drawing').length}/{workspace.documents.filter(document => document.kind === 'drawing').length}</em></span><button className="icon-button" onClick={() => props.onUpload(undefined, false, 'drawing', initialLevelId)} title="Lägg till ritning" aria-label="Lägg till ritning"><Plus size={13} /></button></div>
        {documentRows(documents.filter(document => document.kind === 'drawing'))}
        {!documents.some(document => document.kind === 'drawing') && <p className="library-note">{workspace.documents.some(document => document.kind === 'drawing') ? 'Inga ritningar matchar filtret.' : 'Inga registrerade ritningar.'}</p>}
        <div className="library-section-heading"><span>Övriga underlag <em>{documents.filter(document => document.kind !== 'drawing').length}/{workspace.documents.filter(document => document.kind !== 'drawing').length}</em></span><button className="icon-button" onClick={() => props.onUpload(undefined, false, 'document', initialLevelId)} title="Lägg till övrigt underlag" aria-label="Lägg till övrigt underlag"><Plus size={13} /></button></div>
        {documentRows(documents.filter(document => document.kind !== 'drawing'))}
        {!documents.some(document => document.kind !== 'drawing') && <p className="library-note">{workspace.documents.some(document => document.kind !== 'drawing') ? 'Inga övriga underlag matchar filtret.' : 'Inga övriga underlag ännu.'}</p>}
        {(query || registerLevelId || props.discipline) && <button className="text-button" onClick={() => { setQuery(''); selectLevel(''); props.onDiscipline('') }}>Rensa filter</button>}
      </div>
      <div className="library-footer"><button className="button full-width" onClick={() => props.onUpload(undefined, false, undefined, initialLevelId)}><Upload size={13} />Ladda upp underlag</button></div>
    </>}
    {tab === 'issues' && <div className="library-scroll"><div className="library-section-heading"><span>Registrerade problem</span></div>{issues.map(issue => <button className={`issue-library-row ${props.selectedIssueId === issue.id ? 'selected' : ''}`} key={issue.id} onClick={() => props.onIssue(issue)}><Circle size={10} className={`issue-status ${issue.status}`} fill="currentColor" /><span><strong>{issue.title}</strong><small>{issueStatusLabel[issue.status]}{issue.recheck ? ` · Kontroll: ${issue.recheck.label}` : ''} · {(issue.location ?? issue.analysisLocation)?.kind === 'model' ? 'Modell' : issue.location?.kind === 'drawing' ? `Ritning · s. ${issue.location.page}` : 'Ej placerat'}</small></span><ChevronRight size={12} /></button>)}{!issues.length && <div className="library-empty">Inga problem att visa. Välj en plats i modellen eller ritningen och registrera ett problem.</div>}<button className="button full-width review-entry" onClick={props.onReview}>Granska förslag från rapport</button></div>}
    {tab === 'jobs' && <div className="library-scroll"><div className="library-section-heading"><span>Bearbetning</span></div>{workspace.jobs.map(job => <div className="job-row" key={job.id}><span className={`job-status-dot ${job.status}`} /> <div><strong>{job.type === 'document-index' || job.type === 'index_document' ? 'Dokumentindexering' : job.type === 'model-conversion' || job.type === 'convert_model' ? 'Modellkonvertering' : job.type}</strong><small>{job.step || ({ queued: 'I kö', running: 'Bearbetas', completed: 'Klart', succeeded: 'Klart', failed: 'Misslyckades' }[job.status] ?? job.status)}</small>{job.error && <p className="job-error">{job.error}</p>}<div className="job-row-actions">{job.status === 'failed' && <button className="text-button" onClick={() => props.onJobAction(job.id, 'retry')}>Försök igen</button>}{['queued', 'running'].includes(job.status) && <button className="text-button" onClick={() => props.onJobAction(job.id, 'cancel')}>Avbryt jobb</button>}</div></div></div>)}{!workspace.jobs.length && <div className="library-empty">Inga bearbetningsjobb.</div>}{activeJobs.length > 0 && props.devEndpoints && <div className="job-actions"><p>Lokal drift: en separat worker bearbetar kön.</p><button className="button full-width" disabled={props.processing} onClick={props.onProcessJobs}>{props.processing ? <LoaderCircle size={12} className="spin" /> : null}Bearbeta väntande jobb</button></div>}</div>}
  </aside>
}
