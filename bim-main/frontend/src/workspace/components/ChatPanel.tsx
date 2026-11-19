import { useEffect, useRef, useState, type FormEvent } from 'react'
import ReactMarkdown from 'react-markdown'
import { ArrowUp, Box, ChevronDown, FileText, MessageSquare, Plus, Search, Square, X } from 'lucide-react'
import * as api from '../api'
import { chatContextItems, projectChatScope, startConversationId } from '../utils/chatContext'
import { chatRetryInput } from '../utils/chatRetry'
import { hasGraphResult, objectRefForQuestion, searchAnchor } from '../utils/visualContext'
import { isModelSource, requestId, sourceLabel, type ChatSource, type Conversation, type Issue, type Message, type Model, type ObjectRef, type ObjectSelection, type WorkspaceDocument } from '../types'

import type { ReviewRequest } from '../reviewTypes'

type Props = {
  onReview?: (request: ReviewRequest) => void
  buildingId: string; conversations: Conversation[]; documents: WorkspaceDocument[]; models: Model[]; selectedIssue: Issue | null
  selectedObject: ObjectSelection | null; onSource: (source: ChatSource) => void; onRefresh: () => Promise<void>
}
type NoteScope = 'auto' | 'linked' | 'project'
type DraftFilters = { objectRef?: ObjectRef; includeNotes: boolean; noteScope: NoteScope }

// Older saved answers included operator instructions. Keep the original record
// and its citations intact, and translate only the generated status for display.
function answerText(message: Message) {
  const coverage = message.searchCoverage
  if (message.mode !== 'graph' || !coverage?.files?.some(file => file.status === 'graph-unavailable')
    || !coverage.limitation?.includes('Relationsgraf saknas')) return message.content
  if (!message.citations.length) return coverage.graphMode === 'shared'
    ? 'Jag kunde inte jämföra problemen i det här svaret. Ställ frågan igen för att jämföra sparade objektkopplingar.'
    : 'Jag kunde inte se hur objekten var kopplade i den valda modellen.'
  return message.content.replace(coverage.limitation, 'Vissa modeller kunde inte kontrolleras.')
}

function MessageEvidence({ message }: { message: Message }) {
  const scope = message.searchScope; const coverage = message.searchCoverage
  const unfinished = ['interrupted', 'failed', 'incomplete'].includes(message.status)
  const reason = message.status === 'interrupted' ? message.incompleteReason === 'stream-abandoned' ? 'Svaret avbröts.' : 'Svaret stoppades.' : message.status === 'failed' ? 'Svaret kunde inte slutföras.'
    : message.incompleteReason === 'length' ? 'Svaret nådde sin längdgräns.'
    : message.incompleteReason === 'empty-response' ? 'AI-tjänsten lämnade inget svar.'
    : message.incompleteReason === 'content_filter' ? 'Svaret avbröts av AI-tjänstens innehållsfilter.' : 'AI-tjänsten avslutade inte svaret.'
  const fileLabel = (versionId: string) => {
    const file = scope?.files?.find(file => file.versionId === versionId)
    return file ? `${file.title} · ${file.revision}` : `Filrevision ${versionId}`
  }
  // The issue answer already states scope and truncation. Its sources open the saved revisions.
  if (message.mode === 'records' && coverage?.queryKind === 'issues' && message.status === 'completed') return null
  const files = coverage?.files?.length ? coverage.files.map(file => file.versionId) : scope?.versionIds ?? []
  if (!unfinished && !files.length) return null
  return <div className="message-evidence">
    {unfinished && <p className="message-evidence-warning"><strong>Ofullständigt svar.</strong> {reason}</p>}
    {!!files.length && <details className="message-evidence-details"><summary>Underlag</summary>
      <ul>{files.map(versionId => <li key={versionId}>{fileLabel(versionId)}</li>)}</ul>
    </details>}
  </div>
}

export function ChatPanel({ buildingId, conversations, documents, models, selectedIssue, selectedObject, onSource, onRefresh, onReview }: Props) {
  const lastConversationKey = `bim.chat:${buildingId}`
  const [conversationId, setConversationId] = useState<string | null>(() => { let saved: string | null = null; try { saved = localStorage.getItem(lastConversationKey) } catch { /* optional local preference */ } return startConversationId(conversations, saved) })
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState(''); const [error, setError] = useState('')
  const [loading, setLoading] = useState(false); const [streaming, setStreaming] = useState(false)
  const [draftScope, setDraftScope] = useState<string[] | null>(null)
  const [issueContext, setIssueContext] = useState(true)
  const [dismissedObject, setDismissedObject] = useState<string | null>(null)
  const [draftFilters, setDraftFilters] = useState<DraftFilters | null>(null)
  const [searchResult, setSearchResult] = useState<{ question: string; data: api.SearchResult } | null>(null)
  const sendController = useRef<AbortController | null>(null)
  const [searching, setSearching] = useState(false)
  const searchController = useRef<AbortController | null>(null)
  const active = useRef<{ controller: AbortController; requestId: string; conversationId: string; messageId?: string } | null>(null)
  const skipConversationFetch = useRef<string | null>(null)
  const epoch = useRef(0); const scroll = useRef<HTMLDivElement>(null); const textarea = useRef<HTMLTextAreaElement>(null)
  const contextItems = chatContextItems(documents, models)
  // D-171: the chat always covers the selected building. A selected object from
  // an older ready revision joins the scope so its focus is kept.
  const objectKey = selectedObject ? JSON.stringify([selectedObject.versionId, selectedObject.objectId, selectedObject.indexGenerationId]) : null
  const projectIds = projectChatScope(contextItems)
  const objectVersion = selectedObject && objectKey !== dismissedObject && contextItems.some(item => item.id === selectedObject.versionId && item.ready) ? selectedObject.versionId : null
  const versionIds = draftScope ?? (objectVersion && !projectIds.includes(objectVersion) ? [...projectIds, objectVersion] : projectIds)
  const objectContext: ObjectRef | undefined = selectedObject && objectKey !== dismissedObject && versionIds.includes(selectedObject.versionId)
    ? { versionId: selectedObject.versionId, objectId: selectedObject.objectId, indexGenerationId: selectedObject.indexGenerationId } : undefined
  const filters: DraftFilters = draftFilters ?? { objectRef: objectContext, includeNotes: true, noteScope: 'auto' }
  const requestScope = () => ({ versionIds: versionIds.length ? [...versionIds] : undefined, ...structuredClone(filters), objectRef: objectRefForQuestion(input, filters.objectRef) })
  const label = (source: ChatSource) => sourceLabel(source, source.title && 'revision' in source && source.revision ? [] : documents, source.title && 'revision' in source && source.revision ? [] : models)

  const renderAnswer = (text: string, citations: ChatSource[]) => (
    <ReactMarkdown components={{ a: ({ href, children }) => {
      const match = href?.match(/^#source-(\d+)$/)
      const source = match ? citations[Number(match[1]) - 1] : null
      if (source) return <button className="inline-citation" onClick={() => onSource(source)} title={label(source)}>{children}</button>
      if (match || href?.includes('#source-') || /^\d+$/.test(String(children))) return <span title="Hänvisningen saknar giltig källa">{children}</span>
      return <a href={href} target="_blank" rel="noreferrer">{children}</a>
    } }}>{text.replace(/\[(\d+)\](?!\()/g, '[$1](#source-$1)')}</ReactMarkdown>
  )

  const updateInput = (value: string) => {
    if (value.length && !input.length) { setDraftScope([...versionIds]); setDraftFilters(structuredClone(filters)) }
    if (!value.length) { setDraftScope(null); setDraftFilters(null) }
    setInput(value)
  }
  const removeObject = () => { const object = filters.objectRef; setDismissedObject(object ? JSON.stringify([object.versionId, object.objectId, object.indexGenerationId]) : null); if (draftFilters) setDraftFilters({ ...draftFilters, objectRef: undefined }) }

  useEffect(() => { if (!conversationId && conversations.length) setConversationId(startConversationId(conversations, null)) }, [conversationId, conversations])
  useEffect(() => { if (conversationId) try { localStorage.setItem(lastConversationKey, conversationId) } catch { /* optional local preference */ } }, [conversationId, lastConversationKey])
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
    searchController.current?.abort(); sendController.current?.abort()
    const pending = active.current
    pending?.controller.abort()
    if (pending?.messageId) void api.cancelMessage(pending.messageId).catch(() => {})
  }, [])

  const stop = async () => {
    const pending = active.current
    sendController.current?.abort(); sendController.current = null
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
      setConversationId(conversation.id); setInput(''); setDismissedObject(null); setDraftScope(null); setDraftFilters(null); setSearchResult(null)
      await onRefresh(); textarea.current?.focus()
    } catch (error) { setError((error as Error).message) }
  }
  const send = async (event: FormEvent) => {
    event.preventDefault(); const text = input.trim(); if (!text || streaming || loading) return
    // Capture the draft before conversation creation or refresh can change tabs or revisions.
    const { objectRef: focusRef, ...sentScope } = requestScope(); const sentIssueId = issueContext ? selectedIssue?.id : undefined
    await sendMessage({ message: text, ...sentScope, focusRef, issueId: sentIssueId })
  }
  const sendMessage = async (body: NonNullable<Message['retryInput']>, retry?: Message) => {
    if (streaming || loading) return
    const text = body.message
    setError(''); setStreaming(true)
    const id = requestId(); const controller = new AbortController(); sendController.current = controller; const generation = ++epoch.current
    const sentVisual = retry?.visualContext ?? null
    let targetConversation = conversationId
    try {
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
      if (!retry) { setInput(''); setDraftScope(null); setDraftFilters(null); setSearchResult(null) }
      setMessages(items => [...items, { id: `user-${id}`, role: 'user', content: text, status: 'completed', citations: [], requestId: id, visualContext: sentVisual }, { id: assistantId, role: 'assistant', content: '', status: 'streaming', citations: [], requestId: id, retryInput: body, visualContext: sentVisual }])
      await api.streamMessage(targetConversation, { ...body, requestId: id }, (eventName, data) => {
        if (active.current !== pending || controller.signal.aborted || data.requestId && data.requestId !== id) return
        if (data.messageId) pending.messageId = data.messageId
        setMessages(items => items.map(message => message.requestId === id && message.role === 'assistant' ? {
          ...message, id: data.messageId ?? message.id,
          ...(eventName === 'citations' ? { citations: data.citations ?? [], mode: data.mode ?? message.mode, searchScope: data.searchScope, searchCoverage: data.searchCoverage, toolResults: data.toolResults, issueContext: data.issueContext, visualContext: data.visualContext ?? message.visualContext } : {}),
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
    const question = input.trim(); if (!question || searching || streaming) return
    searchController.current?.abort(); const controller = new AbortController(); searchController.current = controller
    const { objectRef, ...scope } = requestScope(); setSearching(true); setError('')
    try {
      const data = await api.search(buildingId, { question, ...scope, ...searchAnchor(question, objectRef) }, controller.signal)
      if (!controller.signal.aborted) setSearchResult({ question, data })
    } catch (cause) { if (!controller.signal.aborted) setError((cause as Error).message) }
    finally { if (searchController.current === controller) { searchController.current = null; setSearching(false) } }
  }
  return <aside className="chat-panel" aria-label="Dokumentchatt">
    <header className="chat-header"><div><MessageSquare size={15} /><strong>Chatt</strong><span className="muted">med dina underlag</span><span className="conversation-picker" title="Tidigare konversationer"><ChevronDown size={13} /><select aria-label="Konversation" value={conversationId ?? ''} disabled={loading} onChange={event => void chooseConversation(event.target.value)}><option value="" disabled>Ny konversation</option>{conversations.map(conversation => <option key={conversation.id} value={conversation.id}>{conversation.title || 'Konversation'}</option>)}</select></span></div><button className="icon-button" title="Ny konversation" aria-label="Ny konversation" onClick={newConversation}><Plus size={16} /></button></header>

    <div className="chat-messages" ref={scroll} aria-live="polite" aria-busy={streaming}>
      {loading ? <div className="quiet-state">Hämtar konversation…</div> : !messages.length ? <div className="chat-empty"><span className="empty-chat-icon"><MessageSquare size={23} strokeWidth={1.4} /></span><h2>Fråga dina underlag.</h2><p>Sök i text från rapporter och ritningar, modelluppgifter och sparade anteckningar. Källorna öppnas i rätt revision.</p><div className="chat-suggestions"><button onClick={() => { updateInput('Vilka problem beskrivs i rapporterna?'); textarea.current?.focus() }}>Hitta problem i rapporterna <ArrowUp size={13} /></button><button onClick={() => { updateInput('Sammanfatta underlagen och ange källor.'); textarea.current?.focus() }}>Sammanfatta med källor <ArrowUp size={13} /></button></div></div> : messages.map(message => <article className={`chat-message ${message.role}`} key={message.id}>
        {message.role === 'user' ? <div className="user-message">{message.content}</div> : <><div className="assistant-label"><span>{message.mode === 'sources' || message.mode === 'source_only' || message.mode === 'extracts' || message.mode === 'retrieval' ? 'Källutdrag' : message.mode === 'records' ? 'Rapporterade problem' : message.mode === 'calculation' ? 'Modellberäkning' : 'Byggblick'}</span>{message.status === 'streaming' && <span className="typing-dot" />}</div><div className="message-content">{renderAnswer(answerText(message) || (message.status === 'streaming' ? 'Söker i underlagen…' : message.status === 'interrupted' ? 'Svaret stoppades.' : ['failed', 'incomplete'].includes(message.status) ? 'Svaret kunde inte slutföras.' : 'Inget svar returnerades.'), message.citations)}</div><MessageEvidence message={message} />{onReview && message.mode !== 'records' && !hasGraphResult(message) && message.searchCoverage?.queryKind !== 'material' && !message.toolResults?.some(result => result.coverage?.queryKind === 'material') && message.searchCoverage?.retrievalEngine !== 'llamaindex' && Array.isArray(message.searchScope?.generations) && message.status !== 'streaming' && <button className="text-button" onClick={() => {
          const scope = message.searchScope!
          const question = message.retryInput?.message ?? (message.requestId ? messages.find(row => row.role === 'user' && row.requestId === message.requestId)?.content : undefined)
          if (!question) { setError('Originalfrågan saknas för svaret. Skriv en ny fråga och välj Granska urval.'); return }
          const modelIds = scope.files?.filter(file => file.kind === 'model').map(file => file.versionId) ?? []
          const generations = (scope.generations as { versionId: string; indexGenerationId: string }[]).filter(item => modelIds.includes(item.versionId))
          if (generations.length !== modelIds.length || generations.some(item => !item.indexGenerationId)) { setError('Det gamla svarets modellgenerationer saknas. Gör en ny granskning med valda underlag.'); return }
          onReview({ question, versionIds: modelIds, objectRef: scope.objectRef ?? undefined,
            generations: Object.fromEntries(generations.map(item => [item.versionId, item.indexGenerationId])),
            query: scope.structuredQuery && !('clarification' in scope.structuredQuery) ? scope.structuredQuery : undefined })
        }}>Granska svarets objekturval</button>}{message.citations.length > 0 && <details className="message-sources"><summary>Källor · {message.citations.length}</summary>{message.citations.map((source, index) => <button className="source-card" key={index} onClick={() => onSource(source)}>{'kind' in source && source.kind === 'model' ? <Box size={14} /> : <FileText size={14} />}<span>{label(source)}</span><span className="source-number">{index + 1}</span></button>)}</details>}</>}
        {message.role === 'assistant' && ['streaming', 'interrupted', 'failed', 'incomplete'].includes(message.status) && !streaming && <div className="message-evidence">
          {chatRetryInput(message, messages) ? <><button className="text-button" disabled={loading} onClick={() => { const body = chatRetryInput(message, messages); if (body) void sendMessage(body, message) }}>{message.status === 'streaming' ? 'Avbryt och försök igen' : 'Försök igen'}</button><p>Nytt försök gör en ny sökning. Ändrade anteckningar kan ge andra källor. Bifogad bild och dess modellgenerationer bevaras. Det gamla svaret sparas.</p></> : <p>Frågans ursprungliga urval saknas. Skriv frågan igen.</p>}
        </div>}
      </article>)}
      {searchResult && <section className="chat-message assistant" aria-label="Sökträffar utan AI"><div className="assistant-label">Sökträffar · utan AI</div><p>{searchResult.question}</p>{searchResult.data.toolAnswer && <div className="message-content">{renderAnswer(searchResult.data.toolAnswer, searchResult.data.results)}</div>}{searchResult.data.calculationAnswer && <div className="message-content"><ReactMarkdown>{searchResult.data.calculationAnswer}</ReactMarkdown></div>}{!searchResult.data.toolAnswer && searchResult.data.coverage?.queryKind === 'issues' && <p>Rapporterade problem i urvalet: {searchResult.data.coverage.issueCount}. Visar {searchResult.data.results.length}.</p>}{searchResult.data.coverage && searchResult.data.coverage.queryKind !== 'issues' && <details><summary>Urval och täckning</summary><p>{searchResult.data.coverage.noteCount ?? 0} anteckningsrevisioner i urvalet.</p><p>{searchResult.data.coverage.noteContent}</p><p>{searchResult.data.coverage.attachmentContent}</p>{searchResult.data.coverage.files?.map(file => <p key={file.versionId}>{contextItems.find(item => item.id === file.versionId)?.title ?? 'Underlag'}: {file.limitation ?? (file.kind === 'model' ? 'Modelluppgifter.' : 'Dokumenttext.')}{!!file.ocrPages?.length && ` ${file.ocrPages.length} sidor med OCR-text; kontrollera mot original.`}{!!file.ocrGaps?.length && ` OCR-luckor på ${file.ocrGaps.length} sidor.`}{!!file.pagesWithoutText?.length && ` ${file.pagesWithoutText.length} sidor saknar sökbar text.`}</p>)}</details>}{searchResult.data.results.length ? <div className="message-sources">{searchResult.data.results.map((source, index) => <button className="source-card" key={index} onClick={() => onSource(source)}>{isModelSource(source) ? <Box size={14} /> : <FileText size={14} />}<span>{label(source)}{searchResult.data.toolAnswer && searchResult.data.coverage?.queryKind === 'issues' ? <span className="source-number">{index + 1}</span> : <small style={{ display: 'block', whiteSpace: 'pre-wrap' }}>{source.excerpt}</small>}</span></button>)}</div> : !searchResult.data.toolAnswer && <p>Inga matchande källor i urvalet.</p>}</section>}
    </div>
    {error && <div className="inline-error" role="alert">{error}<button className="icon-button" aria-label="Stäng felmeddelande" onClick={() => setError('')}><X size={13} /></button></div>}
    <div className="chat-compose-wrap">
      {(selectedIssue || filters.objectRef) && <div className="chat-context chat-context-selection">{selectedIssue && issueContext && <span className="context-chip" title={selectedIssue.title}>Valt problem<button aria-label="Ta bort problem från chattkontext" onClick={() => setIssueContext(false)}><X size={11} /></button></span>}{selectedIssue && !issueContext && <button className="text-button" onClick={() => setIssueContext(true)}>+ valt problem</button>}{filters.objectRef && <span className="context-chip" title={filters.objectRef.objectId}>Objekt: {filters.objectRef.objectId}<button aria-label="Ta bort objekt från sökurval" onClick={removeObject}><X size={11} /></button></span>}</div>}
      {filters.objectRef && !input && !streaming && <div className="chat-context chat-context-selection" aria-label="Utforska objekt">
        {[
          ['Anslutningar', 'Visa anslutna objekt'],
          ['Påverkan', 'Vad kan påverkas om objektet går sönder? Vilka problem och ritningar hör dit?'],
          ['Materialmängder', 'Visa materialmängder för valt objekt'],
          ['Anteckningar', 'Visa anteckningar på kopplade objekt'],
          ['Vägar till…', 'Visa alla vägar till '],
        ].map(([label, question]) => <button key={label} type="button" className="text-button" onClick={() => {
          updateInput(question)
          textarea.current?.focus()
        }}>{label}</button>)}
      </div>}
      {!versionIds.length && <p className="chat-context-empty">Inga färdiga filer i byggnaden än. Anteckningar och ärenden söks ändå.</p>}
      <form className="chat-compose" onSubmit={send}><textarea ref={textarea} value={input} onChange={event => updateInput(event.target.value)} placeholder="Fråga om byggnaden eller underlagen…" aria-label="Meddelande" rows={2} onKeyDown={event => { if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) { event.preventDefault(); void send(event) } }} /><div className="compose-actions">{draftScope && <span>Kontext låst för utkastet</span>}{onReview && <button type="button" className="text-button" disabled={!input.trim() || searching || streaming || !versionIds.length} onClick={() => onReview({ question: input.trim(), versionIds: [...versionIds], objectRef: requestScope().objectRef })}>Granska urval</button>}<button type="button" className="text-button" aria-label="Sök utan AI" disabled={!input.trim() || searching || streaming} onClick={() => void runSearch()}><Search size={13} />{searching ? 'Söker…' : 'Sök'}</button>{streaming ? <button type="button" className="send-button stop" aria-label="Stoppa svar" onClick={() => void stop()}><Square size={12} fill="currentColor" /></button> : <button type="submit" className="send-button" disabled={!input.trim() || loading} aria-label="Skicka meddelande"><ArrowUp size={17} /></button>}</div></form>
    </div>
  </aside>
}
