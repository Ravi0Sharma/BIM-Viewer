import { useEffect, useRef, useState, type FormEvent } from 'react'
import ReactMarkdown from 'react-markdown'
import { ArrowUp, Box, ChevronDown, FileText, MessageSquare, Plus, Search, Square, X } from 'lucide-react'
import * as api from './api'
import { chatContextItems, chatContextStatus, resolveChatScope, type ChatScope } from './chatContext'
import { isModelSource, requestId, sourceLabel, type ChatSource, type Conversation, type Issue, type Message, type Model, type ObjectRef, type ObjectSelection, type WorkspaceDocument } from './types'

type Props = {
  buildingId: string; conversations: Conversation[]; documents: WorkspaceDocument[]; models: Model[]; selectedIssue: Issue | null
  activeVersionIds: string[]; openVersionIds: string[]; selectedObject: ObjectSelection | null; aiMode: string; onSource: (source: ChatSource) => void; onRefresh: () => Promise<void>
}
const scopeLabels: Record<ChatScope, string> = { active: 'Aktuell flik', open: 'Öppna flikar', all: 'Allt projektinnehåll', manual: 'Eget urval' }
type NoteScope = 'linked' | 'project'
type DraftFilters = { objectRef?: ObjectRef; includeNotes: boolean; noteScope: NoteScope }

export function ChatPanel({ buildingId, conversations, documents, models, selectedIssue, selectedObject, activeVersionIds, openVersionIds, aiMode, onSource, onRefresh }: Props) {
  const [conversationId, setConversationId] = useState<string | null>(conversations[0]?.id ?? null)
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState(''); const [error, setError] = useState('')
  const [loading, setLoading] = useState(false); const [streaming, setStreaming] = useState(false)
  const [scopeMode, setScopeMode] = useState<ChatScope>('active'); const [manualScope, setManualScope] = useState<string[]>([])
  const [draftScope, setDraftScope] = useState<string[] | null>(null); const [showScope, setShowScope] = useState(false)
  const [issueContext, setIssueContext] = useState(true)
  const [includeNotes, setIncludeNotes] = useState(true)
  const [noteScope, setNoteScope] = useState<NoteScope | null>(null)
  const [objectContext, setObjectContext] = useState<ObjectRef | undefined>()
  const [draftFilters, setDraftFilters] = useState<DraftFilters | null>(null)
  const [searchResult, setSearchResult] = useState<{ question: string; data: api.SearchResult } | null>(null)
  const [searching, setSearching] = useState(false)
  const searchController = useRef<AbortController | null>(null)
  const active = useRef<{ controller: AbortController; requestId: string; conversationId: string; messageId?: string } | null>(null)
  const skipConversationFetch = useRef<string | null>(null)
  const epoch = useRef(0); const scroll = useRef<HTMLDivElement>(null); const textarea = useRef<HTMLTextAreaElement>(null)
  const contextItems = chatContextItems(documents, models)
  const versionIds = draftScope ?? resolveChatScope(scopeMode, contextItems, activeVersionIds, openVersionIds, manualScope)
  const scopedItems = versionIds.map(id => contextItems.find(item => item.id === id)).filter(item => !!item)
  const filters: DraftFilters = draftFilters ?? { objectRef: objectContext, includeNotes, noteScope: noteScope ?? (scopeMode === 'all' ? 'project' : 'linked') }
  const hasContext = versionIds.length > 0 || Boolean(selectedIssue && issueContext) || (scopeMode === 'all' && filters.includeNotes)
  const requestScope = () => ({ versionIds: !versionIds.length && scopeMode === 'all' ? undefined : [...versionIds], ...structuredClone(filters) })
  const label = (source: ChatSource) => sourceLabel(source, documents, models)
  useEffect(() => { setObjectContext(undefined) }, [selectedObject?.versionId, selectedObject?.objectId, selectedObject?.indexGenerationId])

  const updateInput = (value: string) => {
    if (value.length && !input.length) { setDraftScope([...versionIds]); setDraftFilters(structuredClone(filters)) }
    if (!value.length) { setDraftScope(null); setDraftFilters(null) }
    setInput(value)
  }
  const changeScope = (mode: ChatScope, ids = manualScope) => {
    const next = resolveChatScope(mode, contextItems, activeVersionIds, openVersionIds, ids)
    const objectRef = filters.objectRef && next.includes(filters.objectRef.versionId) ? filters.objectRef : undefined
    if (!objectRef) setObjectContext(undefined)
    setScopeMode(mode); setManualScope(ids)
    setDraftScope(input.length ? next : null)
    if (input.length) setDraftFilters({ ...filters, objectRef, noteScope: noteScope ?? (mode === 'all' ? 'project' : 'linked') })
  }
  const searchObject = () => {
    if (!selectedObject) return
    const { versionId, objectId, indexGenerationId } = selectedObject
    const objectRef = { versionId, objectId, indexGenerationId }
    setObjectContext(objectRef); setScopeMode('manual'); setManualScope([versionId]); setDraftScope(input.length ? [versionId] : null)
    if (input.length) setDraftFilters({ ...filters, objectRef, noteScope: 'linked' })
    textarea.current?.focus()
  }
  const removeObject = () => { setObjectContext(undefined); if (draftFilters) setDraftFilters({ ...draftFilters, objectRef: undefined }) }
  const toggleNotes = (checked: boolean) => { setIncludeNotes(checked); if (draftFilters) setDraftFilters({ ...draftFilters, includeNotes: checked }) }
  const removeContext = (id: string) => {
    const remaining = versionIds.filter(versionId => versionId !== id)
    changeScope(remaining.length ? 'manual' : 'all', remaining)
  }
  const toggleContext = (id: string) => changeScope('manual', versionIds.includes(id) ? versionIds.filter(versionId => versionId !== id) : [...versionIds, id])

  useEffect(() => { if (!conversationId && conversations.length) setConversationId(conversations[0].id) }, [conversationId, conversations])
  useEffect(() => {
    const generation = ++epoch.current; const controller = new AbortController()
    searchController.current?.abort(); searchController.current = null; setSearching(false); setSearchResult(null)
    if (conversationId && skipConversationFetch.current === conversationId) { skipConversationFetch.current = null; setLoading(false); return }
    setMessages([]); setError('')
    if (!conversationId) return
    setLoading(true)
    api.getMessages(conversationId, controller.signal).then(data => { if (generation === epoch.current) setMessages(data) }).catch(error => { if (error.name !== 'AbortError' && generation === epoch.current) setError(error.message) }).finally(() => { if (generation === epoch.current) setLoading(false) })
    return () => controller.abort()
  }, [conversationId])
  useEffect(() => { scroll.current?.scrollTo({ top: scroll.current.scrollHeight, behavior: streaming ? 'instant' : 'smooth' }) }, [messages, streaming])
  useEffect(() => () => {
    searchController.current?.abort()
    const pending = active.current
    pending?.controller.abort()
    if (pending?.messageId) void api.cancelMessage(pending.messageId).catch(() => {})
  }, [])

  const stop = async () => {
    const pending = active.current
    if (!pending) return
    active.current = null; epoch.current++; pending.controller.abort(); setStreaming(false)
    setMessages(items => items.map(message => message.requestId === pending.requestId && message.role === 'assistant' ? { ...message, status: 'interrupted' } : message))
    try {
      const messageId = pending.messageId ?? (await api.getMessages(pending.conversationId)).find(message => message.requestId === pending.requestId && message.role === 'assistant')?.id
      if (messageId) await api.cancelMessage(messageId)
    } catch (error) { setError(`Svaret har stoppats här. Serverns stopp kunde inte bekräftas: ${(error as Error).message}`) }
  }
  const chooseConversation = async (id: string) => { await stop(); setConversationId(id) }
  const newConversation = async () => {
    await stop(); setError('')
    try {
      const conversation = await api.createConversation(buildingId)
      setConversationId(conversation.id); setInput(''); setScopeMode('active'); setNoteScope(null); setManualScope([]); setDraftScope(null); setDraftFilters(null); setObjectContext(undefined); setSearchResult(null); setShowScope(false)
      await onRefresh(); textarea.current?.focus()
    } catch (error) { setError((error as Error).message) }
  }
  const send = async (event: FormEvent) => {
    event.preventDefault(); const text = input.trim(); if (!text || streaming || loading || !hasContext) return
    // Capture the draft before conversation creation or refresh can change tabs or revisions.
    const sentScope = requestScope(); const sentIssueId = issueContext ? selectedIssue?.id : undefined
    setError(''); setStreaming(true)
    const id = requestId(); const controller = new AbortController(); const generation = ++epoch.current
    let targetConversation = conversationId
    try {
      if (!targetConversation) {
        const conversation = await api.createConversation(buildingId); targetConversation = conversation.id
        // No active conversation fetch should overwrite the newly streamed messages.
        skipConversationFetch.current = conversation.id; setConversationId(conversation.id); await onRefresh()
      }
      const pending = { controller, requestId: id, conversationId: targetConversation, messageId: undefined as string | undefined }
      active.current = pending
      const assistantId = `pending-${id}`
      setInput(''); setDraftScope(null); setDraftFilters(null); setSearchResult(null); setMessages(items => [...items, { id: `user-${id}`, role: 'user', content: text, status: 'completed', citations: [], requestId: id }, { id: assistantId, role: 'assistant', content: '', status: 'streaming', citations: [], requestId: id }])
      await api.streamMessage(targetConversation, { message: text, requestId: id, ...sentScope, issueId: sentIssueId }, (eventName, data) => {
        if (active.current !== pending || controller.signal.aborted || data.requestId && data.requestId !== id) return
        if (data.messageId) pending.messageId = data.messageId
        setMessages(items => items.map(message => message.requestId === id && message.role === 'assistant' ? {
          ...message, id: data.messageId ?? message.id,
          ...(eventName === 'citations' ? { citations: data.citations ?? [], mode: data.mode ?? message.mode } : {}),
          ...(eventName === 'token' ? { content: message.content + (data.token ?? '') } : {}),
          ...(eventName === 'done' && data.message ? data.message : {}),
          ...(eventName === 'done' ? { status: data.status ?? data.message?.status ?? 'completed' } : {}),
          ...(eventName === 'error' ? { status: 'failed' } : {}),
        } : message))
        if (eventName === 'error') setError(data.error ?? 'Svaret kunde inte slutföras.')
      }, controller.signal)
      if (active.current === pending) { active.current = null; setStreaming(false); await onRefresh() }
    } catch (error) {
      if ((error as Error).name !== 'AbortError') {
        setError((error as Error).message)
        setMessages(items => items.map(message => message.requestId === id && message.role === 'assistant' ? { ...message, status: 'failed' } : message))
      }
      if (active.current?.requestId === id || generation === epoch.current) { active.current = null; setStreaming(false) }
    }
  }
  const runSearch = async () => {
    const question = input.trim(); if (!question || searching || streaming || !hasContext) return
    searchController.current?.abort(); const controller = new AbortController(); searchController.current = controller
    const scope = requestScope(); setSearching(true); setError('')
    try {
      const data = await api.search(buildingId, { question, ...scope }, controller.signal)
      if (!controller.signal.aborted) setSearchResult({ question, data })
    } catch (cause) { if (!controller.signal.aborted) setError((cause as Error).message) }
    finally { if (searchController.current === controller) { searchController.current = null; setSearching(false) } }
  }
  return <aside className="chat-panel" aria-label="Dokumentchatt">
    <header className="chat-header"><div><MessageSquare size={15} /><strong>Chatt</strong><span className="muted">med dina underlag</span></div><button className="icon-button" title="Ny konversation" aria-label="Ny konversation" onClick={newConversation}><Plus size={16} /></button></header>
    <div className="conversation-bar"><select aria-label="Konversation" value={conversationId ?? ''} disabled={loading} onChange={event => void chooseConversation(event.target.value)}><option value="" disabled>Ny konversation</option>{conversations.map(conversation => <option key={conversation.id} value={conversation.id}>{conversation.title || 'Konversation'}</option>)}</select><ChevronDown size={12} /></div>
    <div className="chat-messages" ref={scroll} aria-live="polite" aria-busy={streaming}>
      {loading ? <div className="quiet-state">Hämtar konversation…</div> : !messages.length ? <div className="chat-empty"><span className="empty-chat-icon"><MessageSquare size={23} strokeWidth={1.4} /></span><h2>Fråga dina underlag.</h2><p>Sök i modeller, rapporter och ritningar. Varje källa öppnas i rätt revision.</p><div className="chat-suggestions"><button onClick={() => { updateInput('Vilka problem beskrivs i rapporterna?'); textarea.current?.focus() }}>Hitta problem i rapporterna <ArrowUp size={13} /></button><button onClick={() => { updateInput('Sammanfatta underlagen och ange källor.'); textarea.current?.focus() }}>Sammanfatta med källor <ArrowUp size={13} /></button></div></div> : messages.map(message => <article className={`chat-message ${message.role}`} key={message.id}>
        {message.role === 'user' ? <div className="user-message">{message.content}</div> : <><div className="assistant-label"><span>{(message.mode ?? aiMode) === 'sources' || message.mode === 'source_only' || message.mode === 'extracts' || message.mode === 'retrieval' ? 'Källutdrag' : message.mode === 'records' ? 'Rapporterade problem' : 'Byggblick'}</span>{message.status === 'streaming' && <span className="typing-dot" />}</div><div className="message-content"><ReactMarkdown components={{ a: ({ href, children }) => { const match = href?.match(/^#source-(\d+)$/); const source = match ? message.citations[Number(match[1]) - 1] : null; const isCitation = Boolean(match || href?.includes('#source-') || /^\d+$/.test(String(children))); return source ? <button className="inline-citation" onClick={() => onSource(source)} title={label(source)}>{children}</button> : isCitation ? <span title="Hänvisningen saknar giltig källa">{children}</span> : <a href={href} target="_blank" rel="noreferrer">{children}</a> } }}>{message.content.replace(/\[(\d+)\](?!\()/g, '[$1](#source-$1)') || (message.status === 'streaming' ? 'Söker i underlagen…' : message.status === 'failed' ? 'Svaret kunde inte slutföras.' : 'Svaret stoppades.')}</ReactMarkdown></div>{message.citations.length > 0 && <div className="message-sources"><span className="eyebrow">Underlag · {message.citations.length}</span>{message.citations.map((source, index) => <button className="source-card" key={index} onClick={() => onSource(source)}>{'kind' in source && source.kind === 'model' ? <Box size={14} /> : <FileText size={14} />}<span>{label(source)}</span><span className="source-number">{index + 1}</span></button>)}</div>}{['interrupted', 'failed'].includes(message.status) && <span className="message-state">{message.status === 'interrupted' ? 'Stoppat' : 'Ofullständigt svar'}</span>}</>}
      </article>)}
      {searchResult && <section className="chat-message assistant" aria-label="Sökträffar utan AI"><div className="assistant-label">Sökträffar · utan AI</div><p>{searchResult.question}</p>{searchResult.data.coverage?.queryKind === 'issues' && <p>Rapporterade problem i urvalet: {searchResult.data.coverage.issueCount}. Visar {searchResult.data.results.length}.</p>}{searchResult.data.coverage && <details><summary>Urval och täckning</summary><p>{searchResult.data.coverage.noteCount ?? 0} anteckningsrevisioner i urvalet.</p><p>{searchResult.data.coverage.noteContent}</p><p>{searchResult.data.coverage.attachmentContent}</p>{searchResult.data.coverage.files?.map(file => <p key={file.versionId}>{contextItems.find(item => item.id === file.versionId)?.title ?? 'Underlag'}: {file.limitation ?? 'Sökning i textlagret.'}{!!file.pagesWithoutText?.length && ` ${file.pagesWithoutText.length} sidor saknar sökbar text.`}</p>)}</details>}{searchResult.data.results.length ? <div className="message-sources">{searchResult.data.results.map((source, index) => <button className="source-card" key={index} onClick={() => onSource(source)}>{isModelSource(source) ? <Box size={14} /> : <FileText size={14} />}<span>{label(source)}<small style={{ display: 'block', whiteSpace: 'pre-wrap' }}>{source.excerpt}</small></span></button>)}</div> : <p>Inga matchande källor i urvalet.</p>}</section>}
    </div>
    {error && <div className="inline-error" role="alert">{error}<button className="icon-button" aria-label="Stäng felmeddelande" onClick={() => setError('')}><X size={13} /></button></div>}
    <div className="chat-compose-wrap">
      <div className="chat-context"><button className={`context-button ${scopeMode !== 'active' ? 'selected' : ''}`} aria-label="Välj underlag för frågan" aria-expanded={showScope} aria-controls="chat-scope-picker" onClick={() => setShowScope(!showScope)}><FileText size={12} />{scopeLabels[scopeMode]}<ChevronDown size={11} /></button>{selectedIssue && issueContext && <span className="context-chip" title={selectedIssue.title}>Valt problem<button aria-label="Ta bort problem från chattkontext" onClick={() => setIssueContext(false)}><X size={11} /></button></span>}{selectedIssue && !issueContext && <button className="text-button" onClick={() => setIssueContext(true)}>+ valt problem</button>}</div>
      <div className="chat-context">{selectedObject && !filters.objectRef && <button className="text-button" onClick={searchObject}><Search size={12} />Sök om objektet</button>}{filters.objectRef && <span className="context-chip" title={filters.objectRef.objectId}>Objekt: {filters.objectRef.objectId}<button aria-label="Ta bort objekt från sökurval" onClick={removeObject}><X size={11} /></button></span>}<label className="text-button"><input type="checkbox" aria-label="Sök i anteckningar" checked={filters.includeNotes} onChange={event => toggleNotes(event.target.checked)} />Anteckningar</label></div>
      <div className="chat-context"><label className="text-button">Ärenden i <select aria-label="Ärendeurval" value={filters.noteScope} disabled={!filters.includeNotes || Boolean(filters.objectRef)} onChange={event => { const value = event.target.value as NoteScope; setNoteScope(value); if (draftFilters) setDraftFilters({ ...draftFilters, noteScope: value }) }}><option value="linked">Valda underlag</option><option value="project">Hela byggnaden</option></select></label>{filters.objectRef && <span className="muted">Begränsat till valt objekt</span>}<button className="text-button" disabled={!filters.includeNotes} onClick={() => { updateInput('Vilka rapporterade problem finns?'); textarea.current?.focus() }}>Visa rapporterade problem</button></div>
      <div className="chat-context-sources" aria-label="Valda underlag">{scopedItems.map(item => <span className="context-chip context-source-chip" key={item.id} title={`${item.title} · ${item.revision}`}>
        {item.kind === 'model' ? <Box size={11} /> : <FileText size={11} />}<span>{item.title} · {item.revision}</span><button aria-label={`Ta bort ${item.title} · ${item.revision} från chattkontext`} onClick={() => removeContext(item.id)}><X size={11} /></button>
      </span>)}</div>
      {!versionIds.length && <p className="chat-context-empty">Inga färdiga underlag i valet. Välj andra underlag.</p>}
      {showScope && <div id="chat-scope-picker" className="scope-picker" role="dialog" aria-label="Underlag i frågan" onKeyDown={event => { if (event.key === 'Escape') setShowScope(false) }}>
        <div className="scope-heading"><strong>Underlag i frågan</strong><span>{versionIds.length} valda</span></div>
        <div className="scope-modes" role="radiogroup" aria-label="Sök i">{(Object.keys(scopeLabels) as ChatScope[]).map(mode => <label key={mode}><input type="radio" name="chat-scope" aria-label={scopeLabels[mode]} value={mode} checked={scopeMode === mode} onClick={() => { if (scopeMode === mode) changeScope(mode, mode === 'manual' ? [...versionIds] : manualScope) }} onChange={() => changeScope(mode, mode === 'manual' ? [...versionIds] : manualScope)} />{scopeLabels[mode]}{mode === 'active' && <small>Automatiskt</small>}</label>)}</div>
        {!contextItems.length && <p>Inga underlag uppladdade.</p>}
        <div className="scope-items">{[...documents.map(document => ({ id: document.id, title: document.title, kind: 'document' as const })), ...models.map(model => ({ id: model.id, title: model.title, kind: 'model' as const }))].map(owner => <div className="scope-document" key={`${owner.kind}-${owner.id}`}><strong>{owner.kind === 'model' ? <Box size={12} /> : <FileText size={12} />}{owner.title}</strong>{contextItems.filter(item => item.ownerId === owner.id && item.kind === owner.kind).map(item => <label key={item.id}><input type="checkbox" aria-label={`${item.title} · ${item.revision}`} checked={versionIds.includes(item.id)} disabled={!item.ready} onChange={() => toggleContext(item.id)} />{item.revision}<span>{chatContextStatus(item)}{item.current ? ' · aktuell' : ''}</span></label>)}</div>)}</div>
        <button className="button small" onClick={() => setShowScope(false)}>Klart</button>
      </div>}
      <form className="chat-compose" onSubmit={send}><textarea ref={textarea} value={input} onChange={event => updateInput(event.target.value)} placeholder="Fråga om byggnaden eller underlagen…" aria-label="Meddelande" rows={2} onKeyDown={event => { if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) { event.preventDefault(); void send(event) } }} /><div className="compose-actions"><span>{draftScope ? 'Kontext låst för utkastet' : 'Källor med exakt revision'}</span><button type="button" className="text-button" aria-label="Sök utan AI" disabled={!input.trim() || searching || streaming || !hasContext} onClick={() => void runSearch()}><Search size={13} />{searching ? 'Söker…' : 'Sök'}</button>{streaming ? <button type="button" className="send-button stop" aria-label="Stoppa svar" onClick={() => void stop()}><Square size={12} fill="currentColor" /></button> : <button type="submit" className="send-button" disabled={!input.trim() || loading || !hasContext} aria-label="Skicka meddelande"><ArrowUp size={17} /></button>}</div></form><p className="chat-footnote">Kontrollera bedömningar mot originalunderlaget.</p>
    </div>
  </aside>
}
