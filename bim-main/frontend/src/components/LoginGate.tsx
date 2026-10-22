import { FormEvent, useState } from 'react'
import { login } from '../api'

type Props = {
  onSuccess: () => void
}

export function LoginGate({ onSuccess }: Props) {
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault()
    if (!password.trim() || submitting) return
    setSubmitting(true)
    setError(null)
    try {
      await login(password)
      onSuccess()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Något gick fel, försök igen')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="login-screen">
      <h1 className="login-brand">Byggblick</h1>
      <section className="login-panel" aria-label="Logga in">
        <div className="login-card">
          <h1>Logga in</h1>
          <p className="login-sub">Ange lösenordet för att fortsätta.</p>
          <form className="login-form" onSubmit={onSubmit}>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Lösenord"
              aria-label="Lösenord"
              aria-invalid={Boolean(error)}
              aria-describedby={error ? 'login-error' : undefined}
              autoFocus
              autoComplete="current-password"
            />
            {error && <div id="login-error" className="login-error" role="alert">{error}</div>}
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {submitting ? 'Loggar in…' : 'Logga in'}
            </button>
          </form>
        </div>
      </section>
    </div>
  )
}
