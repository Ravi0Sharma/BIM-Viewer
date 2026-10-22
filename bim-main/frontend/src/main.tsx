import '@fontsource-variable/tektur'
import { useEffect, useState, type FormEvent } from 'react'
import { createRoot } from 'react-dom/client'
import { WorkspaceApp } from './workspace/App'

function Root() {
  const [session, setSession] = useState<{ required: boolean; authenticated: boolean } | null>(null)
  const [error, setError] = useState('')
  const [password, setPassword] = useState(''); const [busy, setBusy] = useState(false)
  const check = async () => {
    setError('')
    try { const response = await fetch('/auth/session', { credentials: 'include' }); if (!response.ok) throw new Error(); setSession(await response.json()) }
    catch { setError('Kunde inte ansluta till servern. Kontrollera att API-servern körs och försök igen.') }
  }
  useEffect(() => { void check() }, [])
  const login = async (event: FormEvent) => {
    event.preventDefault(); if (!password || busy) return; setBusy(true); setError('')
    try {
      const response = await fetch('/auth/login', { method: 'POST', credentials: 'include', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ password }) })
      if (!response.ok) throw new Error(response.status === 401 ? 'Fel lösenord. Försök igen.' : 'Kunde inte logga in. Försök igen.')
      setSession({ authenticated: true, required: true }); setPassword('')
    } catch (error) { setError((error as Error).message) } finally { setBusy(false) }
  }
  if (session?.authenticated || session && !session.required) return <WorkspaceApp />
  return <main className="login-screen"><h1 className="login-brand">byggblick</h1>{session ? <section className="login-card"><h1>Öppna arbetsytan</h1><p className="login-sub">Ange projektets lösenord.</p><form className="login-form" onSubmit={login}><input type="password" autoFocus autoComplete="current-password" value={password} onChange={event => setPassword(event.target.value)} aria-label="Lösenord" placeholder="Lösenord" />{error && <p className="login-error" role="alert">{error}</p>}<button className="button primary" disabled={!password || busy}>{busy ? 'Öppnar…' : 'Logga in'}</button></form></section> : error ? <section className="login-card"><p className="login-error" role="alert">{error}</p><button className="button" onClick={() => void check()}>Försök igen</button></section> : <p>Laddar arbetsytan…</p>}</main>
}

createRoot(document.getElementById('root')!).render(<Root />)
