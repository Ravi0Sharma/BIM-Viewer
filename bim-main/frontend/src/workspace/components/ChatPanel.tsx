import { useEffect, useRef, useState, type FormEvent } from 'react'
import ReactMarkdown from 'react-markdown'
import { ArrowUp, Box, ChevronDown, FileText, Image as ImageIcon, MessageSquare, Plus, Search, Square, X } from 'lucide-react'
import * as api from '../api'
import { chatContextItems, chatContextStatus, resolveChatScope, type ChatScope } from '../utils/chatContext'
import { chatRetryInput } from '../utils/chatRetry'
import { objectRefForQuestion } from '../utils/visualContext'
import { isModelSource, requestId, sourceLabel, type ChatSource, type Conversation, type Issue, type Message, type Model, type ObjectRef, type ObjectSelection, type WorkspaceDocument, type VisualCaptureInput, type VisualContext } from '../types'

type Props = {
  visual?: { key: string; label: string; revision: number; capture: (versionIds?: string[], objectRef?: ObjectRef) => Promise<VisualCaptureInput> }
  buildingId: string; conversations: Conversation[]; documents: WorkspaceDocument[]; models: Model[]; selectedIssue: Issue | null
  activeVersionIds: string[]; openVersionIds: string[]; selectedObject: ObjectSelection | null; aiMode: string; onSource: (source: ChatSource) => void; onRefresh: () => Promise<void>
}
const scopeLabels: Record<ChatScope, string> = { active: 'Aktuell flik', open: 'Öppna flikar', all: 'Allt projektinnehåll', manual: 'Eget urval' }
type NoteScope = 'auto' | 'linked' | 'project'
type DraftFilters = { objectRef?: ObjectRef; includeNotes: boolean; noteScope: NoteScope }

function MessageEvidence({ message }: { message: Message }) {
  const scope = message.searchScope; const coverage = message.searchCoverage
  const unfinished = ['interrupted', 'failed', 'incomplete'].includes(message.status)
  const reason = message.status === 'interrupted' ? message.incompleteReason === 'stream-abandoned' ? 'Svaret avbröts.' : 'Svaret stoppades.' : message.status === 'failed' ? 'Svaret kunde inte slutföras.'
    : message.incompleteReason === 'length' ? 'Svaret nådde sin längdgräns.'
    : message.incompleteReason === 'empty-response' ? 'AI-tjänsten lämnade inget svar.'
    : message.incompleteReason === 'content_filter' ? 'Svaret avbröts av AI-tjänstens innehållsfilter.' : 'AI-tjänsten avslutade inte svaret.'
  const pagesWithoutText = coverage?.files?.reduce((count, file) => count + (file.pagesWithoutText?.length ?? 0), 0) ?? 0
  const fileLabel = (versionId: string) => {
    const file = scope?.files?.find(file => file.versionId === versionId)
    return file ? `${file.title} · ${file.revision}` : `Filrevision ${versionId}`
  }
  return <div className="message-evidence">
    {unfinished && <p className="message-evidence-warning"><strong>Ofullständigt svar.</strong> {reason}</p>}
    {(coverage?.files?.some(file => file.status === 'index-unavailable') || pagesWithoutText > 0 && !message.visualContext) && <p className="message-evidence-warning">Delar av urvalet saknar sökbart underlag. Se begränsningar nedan.</p>}
    <details className="message-evidence-details"><summary>Underlag och begränsningar</summary>
    {message.status !== 'streaming' && !message.citations.length && !message.issueContext && message.mode !== 'calculation' && <p className="message-evidence-warning">Inga källutdrag är sparade för svaret.</p>}
    {coverage?.truncated && <p className="message-evidence-warning">Källistan är begränsad: {coverage.returnedCount ?? message.citations.length} {(coverage.returnedCount ?? message.citations.length) === 1 ? 'träff visas' : 'träffar visas'}{coverage.queryKind === 'issues' && coverage.issueCount !== undefined ? ` av ${coverage.issueCount}` : ''}. Fler träffar finns.</p>}
    {pagesWithoutText > 0 && <p className="message-evidence-warning">{pagesWithoutText} {pagesWithoutText === 1 ? 'sida saknar' : 'sidor saknar'} sökbar text.</p>}
    {coverage?.files?.some(file => file.status === 'index-unavailable') && <p className="message-evidence-warning">Sökindex saknas för delar av underlaget.</p>}
    {coverage ? <p>Sökningen ger ett urval. Svarets fullständighet är inte verifierad.</p> : message.status !== 'streaming' && <p>Täckning okänd för detta svar.</p>}
      {scope && <><p>Fryst sökurval. En vald fil behöver inte ha gett källutdrag.</p>
        {scope.versionIds.length ? <ul>{scope.versionIds.map(versionId => <li key={versionId}>{fileLabel(versionId)}</li>)}</ul> : <p>Inga filer i sökurvalet.</p>}
        {scope.objectRef && <p>Valt objekt: {scope.objectRef.objectId}</p>}
        {scope.includeNotes && <p>Anteckningar: {scope.noteScope === 'project' ? 'hela byggnaden' : 'kopplade till urvalet'}{coverage?.noteCount !== undefined ? ` · ${coverage.noteCount} sparade revisioner` : ''}.</p>}
      </>}
      {message.issueContext && <p>Valt problem: {message.issueContext.title ?? 'Namnlöst problem'}{message.issueContext.entityRevision !== undefined ? ` · sparad revision ${message.issueContext.entityRevision}` : ''}.</p>}
      {coverage?.queryKind === 'issues' && coverage.issueCount !== undefined && <p>Rapporterade problem i sökurvalet: {coverage.issueCount}.</p>}
      {coverage?.limitation && <p>{coverage.limitation}</p>}
      {coverage?.files?.map(file => <p key={file.versionId}><strong>{fileLabel(file.versionId)}</strong>: {file.limitation ?? (file.status === 'index-unavailable' ? 'Sökindex saknas.' : file.kind === 'model' ? 'Modelluppgifter; ingen geometrisk felanalys.' : 'Sökbar dokumenttext; bilder analyseras inte.')}{!!file.ocrPages?.length && ` ${file.ocrPages.length} sidor med OCR-text; kontrollera mot original.`}{!!file.ocrGaps?.length && ` OCR-luckor på ${file.ocrGaps.length} sidor.`}{!!file.pagesWithoutText?.length && ` ${file.pagesWithoutText.length} sidor saknar sökbar text.`}</p>)}
      {coverage?.noteContent && <p>{coverage.noteContent}</p>}
      {coverage?.attachmentContent && <p>{coverage.attachmentContent}</p>}
    </details>
  </div>
}

export function ChatPanel({ visual, buildingId, conversations, documents, models, selectedIssue, selectedObject, activeVersionIds, openVersionIds, aiMode, onSource, onRefresh }: Props) {
  const [conversationId, setConversationId] = useState<string | null>(conversations[0]?.id ?? null)
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState(''); const [error, setError] = useState('')
  const [loading, setLoading] = useState(false); const [streaming, setStreaming] = useState(false)
  const [scopeMode, setScopeMode] = useState<ChatScope>('active'); const [manualScope, setManualScope] = useState<string[]>([])
  const [draftScope, setDraftScope] = useState<string[] | null>(null); const [showScope, setShowScope] = useState(false)
  const [issueContext, setIssueContext] = useState(true)
  const [dismissedObject, setDismissedObject] = useState<string | null>(null)
  const [draftFilters, setDraftFilters] = useState<DraftFilters | null>(null)
  const [searchResult, setSearchResult] = useState<{ question: string; data: api.SearchResult } | null>(null)
  const [dismissedVisual, setDismissedVisual] = useState<string | null>(null)
  const [preview, setPreview] = useState<string | null>(null)
  const [frozenVisual, setFrozenVisual] = useState<VisualContext | null>(null)
  const captureController = useRef<AbortController | null>(null)
  const visualEnabled = !!visual && dismissedVisual !== visual.key
  useEffect(() => {
    let cancelled = false; setPreview(null)
    if (visualEnabled && visual) void visual.capture().then(capture => { if (!cancelled) setPreview(capture.imageDataUrl) }).catch(() => {})
    return () => { cancelled = true }
  }, [visual?.key, visual?.revision, visualEnabled])
  const [searching, setSearching] = useState(false)
  const searchController = useRef<AbortController | null>(null)
  const active = useRef<{ controller: AbortController; requestId: string; conversationId: string; messageId?: string } | null>(null)
  const skipConversationFetch = useRef<string | null>(null)
  const epoch = useRef(0); const scroll = useRef<HTMLDivElement>(null); const textarea = useRef<HTMLTextAreaElement>(null)
  const contextItems = chatContextItems(documents, models)
  const versionIds = draftScope ?? resolveChatScope(scopeMode, contextItems, activeVersionIds, openVersionIds, manualScope)
  const scopedItems = versionIds.map(id => contextItems.find(item => item.id === id)).filter(item => !!item)
  const objectKey = selectedObject ? JSON.stringify([selectedObject.versionId, selectedObject.objectId, selectedObject.indexGenerationId]) : null
  const objectContext: ObjectRef | undefined = selectedObject && objectKey !== dismissedObject && versionIds.includes(selectedObject.versionId)
    ? { versionId: selectedObject.versionId, objectId: selectedObject.objectId, indexGenerationId: selectedObject.indexGenerationId } : undefined
  const automaticNoteScope = (mode: ChatScope): NoteScope => mode === 'active' ? 'auto' : mode === 'all' ? 'project' : 'linked'
  const filters: DraftFilters = draftFilters ?? { objectRef: objectContext, includeNotes: true, noteScope: automaticNoteScope(scopeMode) }
  const hasContext = versionIds.length > 0 || Boolean(selectedIssue && issueContext) || (scopeMode === 'all' && filters.includeNotes)
  const requestScope = () => ({ versionIds: !versionIds.length && scopeMode === 'all' ? undefined : [...versionIds], ...structuredClone(filters), objectRef: objectRefForQuestion(input, filters.objectRef) })
  const label = (source: ChatSource) => sourceLabel(source, source.title && 'revision' in source && source.revision ? [] : documents, source.title && 'revision' in source && source.revision ? [] : models)

  const updateInput = (value: string) => {
    if (value.length && !input.length) { setDraftScope([...versionIds]); setDraftFilters(structuredClone(filters)) }
    if (!value.length) { setDraftScope(null); setDraftFilters(null) }
    setInput(value)
  }
  const changeScope = (mode: ChatScope, ids = manualScope) => {
    const next = resolveChatScope(mode, contextItems, activeVersionIds, openVersionIds, ids)
    const objectRef = filters.objectRef && next.includes(filters.objectRef.versionId) ? filters.objectRef : undefined
    setScopeMode(mode); setManualScope(ids)
    setDraftScope(input.length ? next : null)
    if (input.length) setDraftFilters({ ...filters, objectRef, noteScope: automaticNoteScope(mode) })
  }
  const removeObject = () => { const object = filters.objectRef; setDismissedObject(object ? JSON.stringify([object.versionId, object.objectId, object.indexGenerationId]) : null); if (draftFilters) setDraftFilters({ ...draftFilters, objectRef: undefined }) }
  const removeContext = (id: string) => {
    const remaining = versionIds.filter(versionId => versionId !== id)
    changeScope('manual', remaining)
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
    searchController.current?.abort(); captureController.current?.abort()
    const pending = active.current
    pending?.controller.abort()
    if (pending?.messageId) void api.cancelMessage(pending.messageId).catch(() => {})
  }, [])

  const stop = async () => {
    const pending = active.current
    captureController.current?.abort(); captureController.current = null; setFrozenVisual(null)
    if (!pending) { epoch.current++; setStreaming(false); return }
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
      setConversationId(conversation.id); setInput(''); setScopeMode('active'); setDismissedObject(null); setManualScope([]); setDraftScope(null); setDraftFilters(null); setSearchResult(null); setShowScope(false); setFrozenVisual(null)
      await onRefresh(); textarea.current?.focus()
    } catch (error) { setError((error as Error).message) }
  }
  const send = async (event: FormEvent) => {
    event.preventDefault(); const text = input.trim(); if (!text || streaming || loading || !hasContext) return
    // Capture the draft before conversation creation or refresh can change tabs or revisions.
    const sentScope = requestScope(); const sentIssueId = issueContext ? selectedIssue?.id : undefined
    await sendMessage({ message: text, ...sentScope, issueId: sentIssueId })
  }
  const sendMessage = async (body: NonNullable<Message['retryInput']>, retry?: Message) => {
    if (streaming || loading) return
    const text = body.message
    setError(''); setStreaming(true)
    const id = requestId(); const controller = new AbortController(); captureController.current = controller; const generation = ++epoch.current
    let sentVisual = retry?.visualContext ?? null
    let targetConversation = conversationId
    try {
      if (!retry && visualEnabled && visual) {
        const capture = await visual.capture(body.versionIds, body.objectRef)
        if (controller.signal.aborted || generation !== epoch.current) return
        sentVisual = await api.createVisualContext(buildingId, capture, controller.signal)
        if (controller.signal.aborted || generation !== epoch.current) return
        setFrozenVisual(sentVisual)
        body = { ...body, visualContextId: sentVisual.id }
      }
      if (retry && targetConversation) {
        const pending = { controller, requestId: id, conversationId: targetConversation }
        active.current = pending
        const history = await api.getMessages(targetConversation, controller.signal)
        if (active.current !== pending || controller.signal.aborted) return
        const saved = history.find(message => message.role === 'assistant' && message.requestId === retry.requestId)
        if (saved) {
          body = chatRetryInput(saved, history) ?? body
          const previous = saved.status === 'streaming' ? await api.cancelMessage(saved.id) : saved
          if (active.current !== pending || controller.signal.aborted) return
          setMessages(items => items.map(message => message.id === retry.id ? previous : message))
        }
        if (active.current !== pending || controller.signal.aborted) return
      }
      if (!targetConversation) {
        const conversation = await api.createConversation(buildingId); targetConversation = conversation.id
        // No active conversation fetch should overwrite the newly streamed messages.
        skipConversationFetch.current = conversation.id; setConversationId(conversation.id); await onRefresh()
      }
      if (controller.signal.aborted) return
      const pending = { controller, requestId: id, conversationId: targetConversation, messageId: undefined as string | undefined }
      active.current = pending
      const assistantId = `pending-${id}`
      if (!retry) { setInput(''); setDraftScope(null); setDraftFilters(null); setSearchResult(null); setFrozenVisual(null) }
      setMessages(items => [...items, { id: `user-${id}`, role: 'user', content: text, status: 'completed', citations: [], requestId: id, visualContext: sentVisual }, { id: assistantId, role: 'assistant', content: '', status: 'streaming', citations: [], requestId: id, retryInput: body, visualContext: sentVisual }])
      await api.streamMessage(targetConversation, { ...body, requestId: id }, (eventName, data) => {
        if (active.current !== pending || controller.signal.aborted || data.requestId && data.requestId !== id) return
        if (data.messageId) pending.messageId = data.messageId
        setMessages(items => items.map(message => message.requestId === id && message.role === 'assistant' ? {
          ...message, id: data.messageId ?? message.id,
          ...(eventName === 'citations' ? { citations: data.citations ?? [], mode: data.mode ?? message.mode, searchScope: data.searchScope, searchCoverage: data.searchCoverage, issueContext: data.issueContext, visualContext: data.visualContext ?? message.visualContext } : {}),
          ...(eventName === 'token' ? { content: message.content + (data.token ?? '') } : {}),
          ...(eventName === 'done' && data.message ? data.message : {}),
          ...(eventName === 'done' ? { status: data.status ?? data.message?.status ?? 'completed' } : {}),
          ...(eventName === 'error' ? { status: 'failed' } : {}),
        } : message))
        if (eventName === 'error') setError(data.error ?? 'Svaret kunde inte slutföras.')
      }, controller.signal)
      if (active.current === pending) { active.current = null; setStreaming(false); await onRefresh() }
    } catch (error) {
      setFrozenVisual(null)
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
      {loading ? <div className="quiet-state">Hämtar konversation…</div> : !messages.length ? <div className="chat-empty"><span className="empty-chat-icon"><MessageSquare size={23} strokeWidth={1.4} /></span><h2>Fråga dina underlag.</h2><p>Sök i text från rapporter och ritningar, modelluppgifter och sparade anteckningar. Källorna öppnas i rätt revision.</p><div className="chat-suggestions"><button onClick={() => { updateInput('Vilka problem beskrivs i rapporterna?'); textarea.current?.focus() }}>Hitta problem i rapporterna <ArrowUp size={13} /></button><button onClick={() => { updateInput('Sammanfatta underlagen och ange källor.'); textarea.current?.focus() }}>Sammanfatta med källor <ArrowUp size={13} /></button></div></div> : messages.map(message => <article className={`chat-message ${message.role}`} key={message.id}>
        {message.role === 'user' ? <div className="user-message">{message.content}{message.visualContext && <button className="message-visual" aria-label="Öppna bild från frågan" onClick={() => onSource({ kind: 'visual', visualContextId: message.visualContext!.id, title: message.visualContext?.drawing ? `Ritning · sida ${message.visualContext.drawing.page}` : 'Fryst modellvy' })}><img src={api.visualContextImageUrl(message.visualContext.id)} alt="Fryst bild från frågan" /><span>{message.visualContext.drawing ? `Sida ${message.visualContext.drawing.page}` : 'Modellvy'} · fryst vid frågan</span></button>}</div> : <><div className="assistant-label"><span>{(message.mode ?? aiMode) === 'sources' || message.mode === 'source_only' || message.mode === 'extracts' || message.mode === 'retrieval' ? 'Källutdrag' : message.mode === 'records' ? 'Rapporterade problem' : message.mode === 'calculation' ? 'Modellberäkning' : 'Byggblick'}</span>{message.status === 'streaming' && <span className="typing-dot" />}</div><div className="message-content"><ReactMarkdown components={{ a: ({ href, children }) => { const match = href?.match(/^#source-(\d+)$/); const source = match ? message.citations[Number(match[1]) - 1] : null; const isCitation = Boolean(match || href?.includes('#source-') || /^\d+$/.test(String(children))); return source ? <button className="inline-citation" onClick={() => onSource(source)} title={label(source)}>{children}</button> : isCitation ? <span title="Hänvisningen saknar giltig källa">{children}</span> : <a href={href} target="_blank" rel="noreferrer">{children}</a> } }}>{message.content.replace(/\[(\d+)\](?!\()/g, '[$1](#source-$1)') || (message.status === 'streaming' ? 'Söker i underlagen…' : message.status === 'interrupted' ? 'Svaret stoppades.' : ['failed', 'incomplete'].includes(message.status) ? 'Svaret kunde inte slutföras.' : 'Inget svar returnerades.')}</ReactMarkdown></div><MessageEvidence message={message} />{message.citations.length > 0 && <details className="message-sources"><summary>Källor · {message.citations.length}</summary>{message.citations.map((source, index) => <button className="source-card" key={index} onClick={() => onSource(source)}>{'kind' in source && source.kind === 'model' ? <Box size={14} /> : <FileText size={14} />}<span>{label(source)}</span><span className="source-number">{index + 1}</span></button>)}</details>}</>}
        {message.role === 'assistant' && ['streaming', 'interrupted', 'failed', 'incomplete'].includes(message.status) && !streaming && <div className="message-evidence">
          {chatRetryInput(message, messages) ? <><button className="text-button" disabled={loading} onClick={() => { const body = chatRetryInput(message, messages); if (body) void sendMessage(body, message) }}>{message.status === 'streaming' ? 'Avbryt och försök igen' : 'Försök igen'}</button><p>Nytt försök gör en ny sökning. Ändrade anteckningar kan ge andra källor. Bifogad bild och dess modellgenerationer bevaras. Det gamla svaret sparas.</p></> : <p>Frågans ursprungliga urval saknas. Skriv frågan igen och välj underlag.</p>}
        </div>}
      </article>)}
      {searchResult && <section className="chat-message assistant" aria-label="Sökträffar utan AI"><div className="assistant-label">Sökträffar · utan AI</div><p>{searchResult.question}</p>{searchResult.data.calculationAnswer && <div className="message-content"><ReactMarkdown>{searchResult.data.calculationAnswer}</ReactMarkdown></div>}{searchResult.data.coverage?.queryKind === 'issues' && <p>Rapporterade problem i urvalet: {searchResult.data.coverage.issueCount}. Visar {searchResult.data.results.length}.</p>}{searchResult.data.coverage && <details><summary>Urval och täckning</summary><p>{searchResult.data.coverage.noteCount ?? 0} anteckningsrevisioner i urvalet.</p><p>{searchResult.data.coverage.noteContent}</p><p>{searchResult.data.coverage.attachmentContent}</p>{searchResult.data.coverage.files?.map(file => <p key={file.versionId}>{contextItems.find(item => item.id === file.versionId)?.title ?? 'Underlag'}: {file.limitation ?? 'Sökning i textlagret.'}{!!file.ocrPages?.length && ` ${file.ocrPages.length} sidor med OCR-text; kontrollera mot original.`}{!!file.ocrGaps?.length && ` OCR-luckor på ${file.ocrGaps.length} sidor.`}{!!file.pagesWithoutText?.length && ` ${file.pagesWithoutText.length} sidor saknar sökbar text.`}</p>)}</details>}{searchResult.data.results.length ? <div className="message-sources">{searchResult.data.results.map((source, index) => <button className="source-card" key={index} onClick={() => onSource(source)}>{isModelSource(source) ? <Box size={14} /> : <FileText size={14} />}<span>{label(source)}<small style={{ display: 'block', whiteSpace: 'pre-wrap' }}>{source.excerpt}</small></span></button>)}</div> : <p>Inga matchande källor i urvalet.</p>}</section>}
    </div>
    {error && <div className="inline-error" role="alert">{error}<button className="icon-button" aria-label="Stäng felmeddelande" onClick={() => setError('')}><X size={13} /></button></div>}
    <div className="chat-compose-wrap">
      {visual && <div className="chat-visual-context" aria-label="Bildkontext">{visualEnabled ? <>{preview ? <img src={preview} alt="Förhandsbild av aktuell vy" /> : <ImageIcon size={22} />}<span>{visual.label}<small>Förhandsbild · ny bild tas vid Skicka</small></span><button className="icon-button" aria-label="Ta bort bilden från frågan" onClick={() => setDismissedVisual(visual.key)}><X size={13} /></button></> : <button className="text-button" onClick={() => setDismissedVisual(null)}><ImageIcon size={14} />Bifoga {visual.label.toLocaleLowerCase('sv-SE')}</button>}</div>}
      {frozenVisual && <div className="chat-visual-context"><img src={api.visualContextImageUrl(frozenVisual.id)} alt="Fryst bild" /><span>Fryst bild bifogad</span></div>}
      <div className="chat-context chat-context-bar"><button className="context-button" aria-label="Välj underlag för frågan" aria-expanded={showScope} aria-controls="chat-scope-picker" onClick={() => setShowScope(!showScope)}><FileText size={12} />Kontext<ChevronDown size={11} /></button><span className="chat-context-hint">{scopeMode === 'active' ? 'Frågan, valda filer och valt objekt' : scopeLabels[scopeMode]}</span></div>
      {(selectedIssue || filters.objectRef) && <div className="chat-context chat-context-selection">{selectedIssue && issueContext && <span className="context-chip" title={selectedIssue.title}>Valt problem<button aria-label="Ta bort problem från chattkontext" onClick={() => setIssueContext(false)}><X size={11} /></button></span>}{selectedIssue && !issueContext && <button className="text-button" onClick={() => setIssueContext(true)}>+ valt problem</button>}{filters.objectRef && <span className="context-chip" title={filters.objectRef.objectId}>Objekt: {filters.objectRef.objectId}<button aria-label="Ta bort objekt från sökurval" onClick={removeObject}><X size={11} /></button></span>}</div>}
      <div className="chat-context-sources" aria-label="Filer i sökurvalet">{scopedItems.map(item => <span className="context-chip context-source-chip" key={item.id} title={`${item.title} · ${item.revision}`}>
        {item.kind === 'model' ? <Box size={11} /> : <FileText size={11} />}<span>{item.title} · {item.revision}</span><button aria-label={`Ta bort ${item.title} · ${item.revision} från chattkontext`} onClick={() => removeContext(item.id)}><X size={11} /></button>
      </span>)}</div>
      {!versionIds.length && <p className="chat-context-empty">Inga färdiga underlag i valet. Välj andra underlag.</p>}
      {showScope && <div id="chat-scope-picker" className="scope-picker" role="dialog" aria-label="Underlag i frågan" onKeyDown={event => { if (event.key === 'Escape') setShowScope(false) }}>
        <div className="scope-heading"><strong>Underlag i frågan</strong><span>{versionIds.length} valda</span></div><p className="scope-context-note">Valda filer avgränsar sökningen; hela filerna skickas inte till AI. Anteckningar och ärenden söks automatiskt. Frågan och valt objekt avgränsar sökningen. Ett eget filurval begränsar även anteckningar.</p>
        <div className="scope-modes" role="radiogroup" aria-label="Sök i">{(Object.keys(scopeLabels) as ChatScope[]).map(mode => <label key={mode}><input type="radio" name="chat-scope" aria-label={scopeLabels[mode]} value={mode} checked={scopeMode === mode} onClick={() => { if (scopeMode === mode) changeScope(mode, mode === 'manual' ? [...versionIds] : manualScope) }} onChange={() => changeScope(mode, mode === 'manual' ? [...versionIds] : manualScope)} />{scopeLabels[mode]}{mode === 'active' && <small>Automatiskt</small>}</label>)}</div>
        {!contextItems.length && <p>Inga underlag uppladdade.</p>}
        <div className="scope-items">{[...documents.map(document => ({ id: document.id, title: document.title, kind: 'document' as const })), ...models.map(model => ({ id: model.id, title: model.title, kind: 'model' as const }))].map(owner => <div className="scope-document" key={`${owner.kind}-${owner.id}`}><strong>{owner.kind === 'model' ? <Box size={12} /> : <FileText size={12} />}{owner.title}</strong>{contextItems.filter(item => item.ownerId === owner.id && item.kind === owner.kind).map(item => <label key={item.id}><input type="checkbox" aria-label={`${item.title} · ${item.revision}`} checked={versionIds.includes(item.id)} disabled={!item.ready} onChange={() => toggleContext(item.id)} />{item.revision}<span>{chatContextStatus(item)}{item.current ? ' · aktuell' : ''}</span></label>)}</div>)}</div>
        <button className="button small" onClick={() => setShowScope(false)}>Klart</button>
      </div>}
      <form className="chat-compose" onSubmit={send}><textarea ref={textarea} value={input} onChange={event => updateInput(event.target.value)} placeholder="Fråga om byggnaden eller underlagen…" aria-label="Meddelande" rows={2} onKeyDown={event => { if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) { event.preventDefault(); void send(event) } }} /><div className="compose-actions"><span>{draftScope ? 'Kontext låst för utkastet' : 'Källor med exakt revision'}</span><button type="button" className="text-button" aria-label="Sök utan AI" disabled={!input.trim() || searching || streaming || !hasContext} onClick={() => void runSearch()}><Search size={13} />{searching ? 'Söker…' : 'Sök'}</button>{streaming ? <button type="button" className="send-button stop" aria-label="Stoppa svar" onClick={() => void stop()}><Square size={12} fill="currentColor" /></button> : <button type="submit" className="send-button" disabled={!input.trim() || loading || !hasContext} aria-label="Skicka meddelande"><ArrowUp size={17} /></button>}</div></form><p className="chat-footnote">Kontrollera bedömningar mot originalunderlaget.</p>
    </div>
  </aside>
}
