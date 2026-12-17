'use client'

import { FormEvent, KeyboardEvent, useCallback, useEffect, useRef, useState } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { LogOut, MessageSquare, Music2, Plus, Send, Trash2 } from 'lucide-react'

type User = { username: string }
type Session = {
  session_id: string
  session_name?: string | null
  created_at?: string | number
  updated_at?: string | number
}
type ChatMessage = {
  id: string
  role: 'user' | 'assistant'
  content: string
  createdAt: string
  error?: boolean
}
type AgentEvent = {
  event?: string
  content?: unknown
  error?: unknown
  tool?: { tool_name?: string; tool_args?: unknown }
  tools?: Array<{ tool_name?: string }>
}

const AGENT_ID = 'ye'

function responseText(value: unknown): string {
  if (typeof value === 'string') return value
  if (value && typeof value === 'object' && 'content' in value) {
    const content = (value as { content?: unknown }).content
    if (typeof content === 'string') return content
  }
  return ''
}

async function readError(response: Response): Promise<string> {
  const raw = await response.text()
  try {
    const parsed = JSON.parse(raw) as { error?: string; detail?: string }
    return parsed.error || parsed.detail || `Error ${response.status}`
  } catch {
    return raw || `Error ${response.status}`
  }
}

function normalizedSessions(value: unknown): Session[] {
  if (Array.isArray(value)) return value as Session[]
  if (value && typeof value === 'object' && 'data' in value) {
    const data = (value as { data?: unknown }).data
    if (Array.isArray(data)) return data as Session[]
  }
  return []
}

function normalizedAgents(value: unknown): Array<Record<string, unknown>> {
  if (Array.isArray(value)) return value as Array<Record<string, unknown>>
  if (!value || typeof value !== 'object') return []
  const record = value as { data?: unknown; agents?: unknown }
  if (Array.isArray(record.data)) return record.data as Array<Record<string, unknown>>
  if (Array.isArray(record.agents)) return record.agents as Array<Record<string, unknown>>
  return []
}

function toChatMessages(value: unknown): ChatMessage[] {
  if (!Array.isArray(value)) return []
  const messages: ChatMessage[] = []
  value.forEach((rawRun, index) => {
    if (!rawRun || typeof rawRun !== 'object') return
    const run = rawRun as Record<string, unknown>
    const input = responseText(run.run_input) || responseText(run.input)
    const output = responseText(run.content) || responseText(run.run_output)
    const createdAt = typeof run.created_at === 'string'
      ? run.created_at
      : typeof run.created_at === 'number'
        ? new Date(run.created_at < 10_000_000_000 ? run.created_at * 1000 : run.created_at).toISOString()
        : new Date().toISOString()
    if (input) messages.push({ id: `u-${index}`, role: 'user', content: input, createdAt })
    if (output) messages.push({ id: `a-${index}`, role: 'assistant', content: output, createdAt })
  })
  return messages
}

function eventMessage(event: AgentEvent): string | null {
  const type = event.event || ''
  const toolName = event.tool?.tool_name || event.tools?.[0]?.tool_name
  if (type === 'RunStarted') return 'Ye está pensando…'
  if (type === 'ToolCallStarted' || type === 'TeamToolCallStarted') {
    return toolName ? `Usando herramienta: ${toolName}` : 'Ye está usando una herramienta…'
  }
  if (type === 'ToolCallCompleted' || type === 'TeamToolCallCompleted') {
    return toolName ? `Terminó: ${toolName}` : 'Herramienta completada'
  }
  if (type === 'RunCompleted') return 'Respuesta completada'
  if (type === 'RunPaused') return 'La ejecución está pausada'
  if (type === 'RunCancelled') return 'Ejecución cancelada'
  if (type === 'RunError' || type === 'ToolCallError') {
    return responseText(event.error) || responseText(event.content) || 'Ocurrió un error durante la ejecución.'
  }
  return null
}

export default function Home() {
  const [authState, setAuthState] = useState<'checking' | 'anonymous' | 'ready'>('checking')
  const [user, setUser] = useState<User | null>(null)
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [loginError, setLoginError] = useState('')
  const [signup, setSignup] = useState(false)
  const [sessions, setSessions] = useState<Session[]>([])
  const [activeSession, setActiveSession] = useState<Session | null>(null)
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [input, setInput] = useState('')
  const [activity, setActivity] = useState<string[]>([])
  const [isStreaming, setIsStreaming] = useState(false)
  const [isLoading, setIsLoading] = useState(false)
  const [isLoadingHistory, setIsLoadingHistory] = useState(false)
  const [agentName, setAgentName] = useState('Ye')
  const [agentReady, setAgentReady] = useState(false)
  const [appError, setAppError] = useState('')
  const [sidebarOpen, setSidebarOpen] = useState(true)
  const textareaRef = useRef<HTMLTextAreaElement>(null)

  const refreshWorkspace = useCallback(async () => {
    setAppError('')
    try {
      const [agentResponse, sessionsResponse] = await Promise.all([
        fetch('/api/agents', { cache: 'no-store' }),
        fetch('/api/sessions', { cache: 'no-store' })
      ])
      if (!agentResponse.ok) throw new Error(await readError(agentResponse))
      if (!sessionsResponse.ok) throw new Error(await readError(sessionsResponse))

      const agents = normalizedAgents(await agentResponse.json() as unknown)
      const ye = agents.find((agent) => agent.agent_id === AGENT_ID || agent.id === AGENT_ID)
      if (ye && typeof ye.name === 'string') setAgentName(ye.name)
      setAgentReady(Boolean(ye))

      const sessionData = await sessionsResponse.json() as unknown
      setSessions(normalizedSessions(sessionData))
    } catch (error) {
      setAppError(error instanceof Error ? error.message : 'No se pudo cargar Ye.')
      setAgentReady(false)
    }
  }, [])

  useEffect(() => {
    let active = true
    fetch('/api/auth/me', { cache: 'no-store' })
      .then(async (response) => {
        if (!response.ok) {
          if (active) setAuthState('anonymous')
          return
        }
        const data = await response.json() as User
        if (!active) return
        setUser(data)
        setAuthState('ready')
        await refreshWorkspace()
      })
      .catch(() => {
        if (active) setAuthState('anonymous')
      })
    return () => { active = false }
  }, [refreshWorkspace])

  const loadSession = useCallback(async (session: Session) => {
    setActiveSession(session)
    setMessages([])
    setActivity([])
    setIsLoadingHistory(true)
    setAppError('')
    try {
      const response = await fetch(`/api/sessions/${encodeURIComponent(session.session_id)}/runs`, { cache: 'no-store' })
      if (!response.ok) throw new Error(await readError(response))
      setMessages(toChatMessages(await response.json() as unknown))
    } catch (error) {
      setAppError(error instanceof Error ? error.message : 'No se pudo abrir la conversación.')
    } finally {
      setIsLoadingHistory(false)
    }
  }, [])

  async function createSession(sessionName = 'Nueva conversación'): Promise<Session> {
    const response = await fetch('/api/sessions', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ sessionName })
    })
    if (!response.ok) throw new Error(await readError(response))
    const created = await response.json() as Session
    if (!created.session_id) throw new Error('No se recibió el identificador de la conversación.')
    setSessions((current) => [created, ...current.filter((item) => item.session_id !== created.session_id)])
    setActiveSession(created)
    setMessages([])
    return created
  }

  async function startNewChat() {
    setAppError('')
    try {
      const session = await createSession()
      setActivity([])
      setInput('')
      textareaRef.current?.focus()
      setActiveSession(session)
    } catch (error) {
      setAppError(error instanceof Error ? error.message : 'No se pudo iniciar una conversación.')
    }
  }

  async function handleLogin(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setLoginError('')
    setIsLoading(true)
    try {
      const response = await fetch(signup ? '/api/auth/signup' : '/api/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, password })
      })
      if (!response.ok) throw new Error(await readError(response))
      const data = await response.json() as User & { confirmationRequired?: boolean; message?: string }
      if (data.confirmationRequired) {
        setLoginError(data.message || 'Confirma tu cuenta por correo y después inicia sesión.')
        setSignup(false)
        return
      }
      setUser(data)
      setPassword('')
      setAuthState('ready')
      await refreshWorkspace()
    } catch (error) {
      setLoginError(error instanceof Error ? error.message : 'No se pudo iniciar sesión.')
    } finally {
      setIsLoading(false)
    }
  }

  async function handleLogout() {
    await fetch('/api/auth/logout', { method: 'POST' })
    setUser(null)
    setSessions([])
    setActiveSession(null)
    setMessages([])
    setAuthState('anonymous')
  }

  async function deleteSession(session: Session) {
    if (!window.confirm(`¿Eliminar “${session.session_name || 'esta conversación'}”?`)) return
    try {
      const response = await fetch(`/api/sessions/${encodeURIComponent(session.session_id)}`, { method: 'DELETE' })
      if (!response.ok) throw new Error(await readError(response))
      setSessions((current) => current.filter((item) => item.session_id !== session.session_id))
      if (activeSession?.session_id === session.session_id) {
        setActiveSession(null)
        setMessages([])
      }
    } catch (error) {
      setAppError(error instanceof Error ? error.message : 'No se pudo eliminar la conversación.')
    }
  }

  function handleSseBlock(block: string, assistantId: string) {
    const lines = block.split(/\r?\n/)
    const eventLine = lines.find((line) => line.startsWith('event:'))?.slice(6).trim()
    const data = lines.filter((line) => line.startsWith('data:')).map((line) => line.slice(5).trim()).join('\n')
    if (!data || data === '[DONE]') return
    try {
      const event = JSON.parse(data) as AgentEvent
      const eventType = event.event || eventLine || ''
      const text = responseText(event.content)
      if (eventType === 'RunContent' || eventType === 'TeamRunContent' || eventType === 'RunOutput') {
        if (text) {
          setMessages((current) => current.map((message) =>
            message.id === assistantId ? { ...message, content: message.content + text } : message
          ))
        }
      }
      const label = eventMessage({ ...event, event: eventType })
      if (label) setActivity((current) => [...current.slice(-3), label])
    } catch {
      // Keep malformed or partial events out of the chat; the SSE reader waits for a full frame.
    }
  }

  async function sendMessage(event?: FormEvent<HTMLFormElement>) {
    event?.preventDefault()
    const messageText = input.trim()
    if (!messageText || isStreaming || isLoadingHistory) return

    setAppError('')
    setInput('')
    setActivity([])
    setIsStreaming(true)

    try {
      const session = activeSession || await createSession(messageText.slice(0, 64))
      if (activeSession && (!activeSession.session_name || activeSession.session_name === 'Nueva conversación')) {
        await fetch(`/api/sessions/${encodeURIComponent(session.session_id)}`, {
          method: 'PATCH',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ sessionName: messageText.slice(0, 64) })
        })
      }

      const userMessage: ChatMessage = {
        id: `user-${Date.now()}`,
        role: 'user',
        content: messageText,
        createdAt: new Date().toISOString()
      }
      const assistantId = `assistant-${Date.now()}`
      setMessages((current) => [...current, userMessage, {
        id: assistantId,
        role: 'assistant',
        content: '',
        createdAt: new Date().toISOString()
      }])

      const response = await fetch(`/api/agents/${AGENT_ID}/runs`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: messageText, sessionId: session.session_id })
      })
      if (!response.ok || !response.body) throw new Error(await readError(response))

      const reader = response.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''
      while (true) {
        const { value, done } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })
        const frames = buffer.split(/\r?\n\r?\n/)
        buffer = frames.pop() || ''
        frames.forEach((frame) => handleSseBlock(frame, assistantId))
      }
      buffer += decoder.decode()
      if (buffer.trim()) handleSseBlock(buffer, assistantId)

      setMessages((current) => current.map((item) =>
        item.id === assistantId && !item.content
          ? { ...item, content: 'No recibí texto en la respuesta. Revisa los eventos o el backend.' }
          : item
      ))
      await refreshWorkspace()
    } catch (error) {
      const message = error instanceof Error ? error.message : 'No se pudo enviar el mensaje.'
      setMessages((current) => {
        const last = current.at(-1)
        if (last?.role === 'assistant' && !last.content) {
          return [...current.slice(0, -1), { ...last, content: message, error: true }]
        }
        return [...current, { id: `error-${Date.now()}`, role: 'assistant', content: message, createdAt: new Date().toISOString(), error: true }]
      })
    } finally {
      setIsStreaming(false)
    }
  }

  function onInputKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault()
      void sendMessage()
    }
  }

  if (authState === 'checking') {
    return <main className="screen-center"><div className="loading-mark"><Music2 size={22} /> Ye</div><p>Comprobando tu sesión…</p></main>
  }

  if (authState === 'anonymous') {
    return (
      <main className="login-screen">
        <section className="login-card">
          <div className="brand-lockup"><span className="brand-icon"><Music2 size={23} /></span><span>YE<span className="brand-dot">.</span></span></div>
          <p className="eyebrow">TU ASISTENTE MUSICAL</p>
          <h1>{signup ? 'Tu música empieza aquí.' : 'Qué gusto verte.'}</h1>
          <p className="muted login-copy">{signup ? 'Crea tu cuenta para conversar con Ye y guardar tus sesiones.' : 'Inicia sesión para conversar con Ye y recuperar tus sesiones.'}</p>
          <form className="login-form" onSubmit={handleLogin}>
            <label htmlFor="username">Correo electrónico</label>
            <input id="username" type="email" autoComplete="username" value={username} onChange={(event) => setUsername(event.target.value)} required />
            <label htmlFor="password">Contraseña</label>
            <input id="password" type="password" minLength={8} maxLength={128} autoComplete={signup ? 'new-password' : 'current-password'} value={password} onChange={(event) => setPassword(event.target.value)} required />
            {loginError && <p className="form-error" role="alert">{loginError}</p>}
            <button className="primary-button login-button" type="submit" disabled={isLoading}>
              {isLoading ? 'Verificando…' : signup ? 'Crear cuenta' : 'Iniciar sesión'}
            </button>
          </form>
          <button className="auth-toggle" type="button" onClick={() => { setSignup(!signup); setLoginError('') }}>{signup ? 'Ya tengo una cuenta' : 'Crear una cuenta'}</button>
          <p className="login-footnote">Tus conversaciones son privadas. El texto se procesa con Google Gemini; evita compartir datos sensibles.</p>
        </section>
      </main>
    )
  }

  return (
    <main className={`app-shell ${sidebarOpen ? '' : 'sidebar-collapsed'}`}>
      <aside className="sidebar">
        <div className="sidebar-brand"><div className="brand-lockup"><span className="brand-icon"><Music2 size={20} /></span><span>YE<span className="brand-dot">.</span></span></div><button className="icon-button collapse-button" title="Ocultar panel" onClick={() => setSidebarOpen(false)}>‹</button></div>
        <button className="new-chat-button" onClick={() => void startNewChat()}><Plus size={17} /> Nueva conversación</button>
        <div className="sidebar-section-title"><span>TUS CONVERSACIONES</span><span className="session-count">{sessions.length}</span></div>
        <div className="session-list">
          {sessions.map((session) => (
            <div className={`session-row ${activeSession?.session_id === session.session_id ? 'selected' : ''}`} key={session.session_id}>
              <button className="session-select" onClick={() => void loadSession(session)}>
                <MessageSquare size={15} />
                <span>{session.session_name || 'Nueva conversación'}</span>
              </button>
              <button className="session-delete" title="Eliminar conversación" onClick={() => void deleteSession(session)}><Trash2 size={14} /></button>
            </div>
          ))}
          {!sessions.length && <p className="empty-sessions">Aún no hay conversaciones.</p>}
        </div>
        <div className="sidebar-bottom">
          <div className="connection-card">
            <span className={`connection-dot ${agentReady ? 'online' : ''}`} />
            <div><strong>{agentReady ? `${agentName} conectado` : 'Ye desconectado'}</strong><small>Tu asistente musical</small></div>
          </div>
          <div className="user-card">
            <div className="avatar">{user?.username.slice(0, 1).toUpperCase() || 'Y'}</div>
            <div className="user-details"><strong>{user?.username}</strong><small>Sesión protegida</small></div>
            <button className="icon-button logout-button" title="Cerrar sesión" onClick={() => void handleLogout()}><LogOut size={17} /></button>
          </div>
        </div>
      </aside>

      <section className="main-panel">
        <header className="topbar">
          <div className="topbar-left">
            {!sidebarOpen && <button className="icon-button reopen-button" title="Mostrar panel" onClick={() => setSidebarOpen(true)}>☰</button>}
            <span className="topbar-kicker">ESTUDIO MUSICAL</span><span className="topbar-divider">/</span><strong>{activeSession?.session_name || 'Nueva conversación'}</strong>
          </div>
          <div className="topbar-status"><span className={`connection-dot ${agentReady ? 'online' : ''}`} />{agentReady ? 'En línea' : 'Sin conexión'}</div>
        </header>

        {(appError || !agentReady) && (
          <div className="notice-banner" role="status">
            {appError || 'No se pudo conectar con Ye. Inténtalo de nuevo en un momento.'}
            <button onClick={() => void refreshWorkspace()}>Reintentar</button>
          </div>
        )}

        <div className="conversation-scroll" id="conversation-scroll">
          {isLoadingHistory ? (
            <div className="conversation-empty"><div className="loader-dot" /><p>Cargando conversación…</p></div>
          ) : messages.length === 0 ? (
            <div className="welcome-block">
              <div className="welcome-orb"><Music2 size={27} /></div>
              <p className="eyebrow">MÚSICA, CON OÍDO Y CONTEXTO</p>
              <h1>¿Qué quieres<br />escuchar hoy?</h1>
              <p className="muted welcome-copy">Explora artistas, géneros y canciones. Puedo consultar mis fuentes musicales y buscar grabaciones en el catálogo.</p>
              <div className="suggestion-grid">
                {[
                  'Recomiéndame música ecuatoriana y enlaza tus fuentes.',
                  '¿Qué hace especial el sonido de Kanye West?',
                  'Busca tres canciones de Julio Jaramillo en iTunes.'
                ].map((suggestion) => <button key={suggestion} onClick={() => setInput(suggestion)}>{suggestion}<span>↗</span></button>)}
              </div>
            </div>
          ) : (
            <div className="message-list">
              {messages.map((message) => (
                <article className={`message-row ${message.role} ${message.error ? 'message-error' : ''}`} key={message.id}>
                  <div className={`message-avatar ${message.role === 'assistant' ? 'ye-avatar' : ''}`}>{message.role === 'assistant' ? <Music2 size={16} /> : (user?.username.slice(0, 1).toUpperCase() || 'T')}</div>
                  <div className="message-body">
                    <div className="message-name">{message.role === 'assistant' ? agentName : 'Tú'}</div>
                    {message.content ? (
                      <div className="markdown-content"><ReactMarkdown remarkPlugins={[remarkGfm]}>{message.content}</ReactMarkdown></div>
                    ) : isStreaming && message.role === 'assistant' ? (
                      <div className="thinking-indicator"><i /><i /><i /><span>{activity.at(-1) || 'Ye está preparando una respuesta…'}</span></div>
                    ) : null}
                    {message.role === 'assistant' && message.id === messages.at(-1)?.id && isStreaming && activity.length > 0 && (
                      <div className="event-feed"><span className="event-feed-title">EVENTOS</span>{activity.slice(-3).map((item, index) => <span key={`${item}-${index}`} className="event-chip">{item}</span>)}</div>
                    )}
                  </div>
                </article>
              ))}
            </div>
          )}
        </div>

        <div className="composer-wrap">
          <form className="composer" onSubmit={(event) => void sendMessage(event)}>
            <textarea
              ref={textareaRef}
              value={input}
              onChange={(event) => setInput(event.target.value)}
              onKeyDown={onInputKeyDown}
              placeholder="Pregúntale algo a Ye…"
              rows={1}
              maxLength={6000}
              disabled={isStreaming || !agentReady}
              aria-label="Mensaje para Ye"
            />
            <button className="send-button" type="submit" disabled={!input.trim() || isStreaming || !agentReady} title="Enviar mensaje">
              {isStreaming ? <span className="send-spinner" /> : <Send size={18} />}
            </button>
          </form>
          <p className="composer-hint">Enter para enviar · Shift + Enter para nueva línea · Ye puede cometer errores</p>
        </div>
      </section>
    </main>
  )
}
