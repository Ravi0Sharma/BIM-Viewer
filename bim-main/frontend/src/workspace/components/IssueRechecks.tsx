import { useState } from 'react'
import * as api from '../api'
import { sourceLabel, type Issue, type Model, type Source } from '../types'
import '../styles/IssueRechecks.css'

export function IssueRechecks({ issue, models, onSource, onRefresh }: {
  issue: Issue; models: Model[]; onSource: (source: Source) => void; onRefresh?: () => Promise<void>
}) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const recheck = issue.recheck
  if (!recheck) return null
  const pending = recheck.history.some(item => ['queued', 'running'].includes(item.jobStatus))
  return <section className="inspector-section issue-rechecks" aria-label="Återkontroll mellan modellrevisioner">
    <h3>Återkontroll · {recheck.label}</h3>
    <p>{recheck.reason}</p>
    <p>Kontrollstatus är skild från ärendets arbetsstatus.</p>
    <details><summary>Kontrollhistorik ({recheck.history.length})</summary>
      <ol>{recheck.history.map(item => <li key={item.jobId}>
        <strong>{item.baseline ? 'Ursprungligt fynd' : item.label}</strong>
        <p><time dateTime={item.createdAt}>{new Date(item.createdAt).toLocaleString('sv-SE')}</time> · {item.reason}</p>
        {item.sourceSnapshots.map(snapshot => {
          const model = models.find(model => model.versions.some(version => version.id === snapshot.versionId))
          const version = model?.versions.find(version => version.id === snapshot.versionId)
          return <p key={snapshot.versionId}>{model?.title ?? 'Modell'} · revision {version?.revision ?? snapshot.versionId} · generation {snapshot.generationId}</p>
        })}
        {item.findings.map((finding, index) => <p key={index}>{finding.classification}{finding.distanceMetres !== undefined && ` · ${(finding.distanceMetres * 1000).toFixed(3)} mm`}</p>)}
        {item.sources.map((source, index) => <button className="inspector-source" key={index} onClick={() => onSource(source)}>{sourceLabel(source, [], models)}</button>)}
      </li>)}</ol>
    </details>
    <p>Ny kontroll använder aktuella revisioner: {recheck.currentVersions.map(snapshot => {
      const model = models.find(model => model.versions.some(version => version.id === snapshot.versionId))
      return `${model?.title ?? 'Modell'} · ${model?.versions.find(version => version.id === snapshot.versionId)?.revision ?? snapshot.versionId}`
    }).join(', ') || 'underlag saknas'}.</p>
    <button className="button small" disabled={busy || pending || !recheck.canRecheck} onClick={async () => {
      setBusy(true); setError('')
      try { await api.recheckIssue(issue.id); await onRefresh?.() }
      catch (error) { setError((error as Error).message) }
      finally { setBusy(false) }
    }}>{busy || pending ? 'Återkontroll pågår…' : 'Kontrollera aktuella revisioner'}</button>
    {error && <p className="inline-error" role="alert">{error}</p>}
  </section>
}
