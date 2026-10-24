import { Component, lazy, Suspense, useMemo, useState, type ComponentType, type ReactNode } from 'react'

type BoundaryProps = { children: ReactNode; onRetry: () => void; label: string }

class ViewportErrorBoundary extends Component<BoundaryProps, { failed: boolean }> {
  state = { failed: false }
  static getDerivedStateFromError() { return { failed: true } }
  render() {
    if (!this.state.failed) return this.props.children
    return <div className="viewport-error-state" role="alert">
      <strong>{this.props.label} kunde inte öppnas.</strong>
      <p>Starta om vyn för att försöka igen.</p>
      <button className="button" onClick={this.props.onRetry}>Försök öppna vyn igen</button>
    </div>
  }
}

/** A new lazy instance retries a failed load; the workspace and its draft stay mounted. */
export function LazyViewport<Props extends object>({ load, viewProps, label = 'Vyn', beforeRetry }: {
  load: () => Promise<{ default: ComponentType<Props> }>; viewProps: Props; label?: string
  beforeRetry?: (retry: () => void) => void
}) {
  const [attempt, setAttempt] = useState(0)
  const Viewport = useMemo(() => lazy(load), [load, attempt])
  const retry = () => setAttempt(previous => previous + 1)
  return <ViewportErrorBoundary key={attempt} label={label} onRetry={() => beforeRetry ? beforeRetry(retry) : retry()}>
    <Suspense fallback={<div className="quiet-state">Laddar {label.toLocaleLowerCase('sv')}…</div>}><Viewport {...viewProps} /></Suspense>
  </ViewportErrorBoundary>
}
