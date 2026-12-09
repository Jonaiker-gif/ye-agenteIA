import { NextResponse } from 'next/server'
import { agentOsFetch, requireAuthUser, userOwnsAgentSession, YE_AGENT_ID } from '@/lib/agentos-server'

type RouteContext = { params: Promise<{ agentId: string }> }

export async function POST(request: Request, context: RouteContext) {
  try {
    const user = await requireAuthUser()
    const { agentId } = await context.params
    if (agentId !== YE_AGENT_ID) {
      return NextResponse.json({ error: 'Agente no encontrado.' }, { status: 404 })
    }

    const body = (await request.json()) as { message?: string; sessionId?: string }
    const message = typeof body.message === 'string' ? body.message.trim() : ''
    const sessionId = typeof body.sessionId === 'string' ? body.sessionId : ''
    if (!message || message.length > 6000) {
      return NextResponse.json({ error: 'Escribe un mensaje de hasta 6000 caracteres.' }, { status: 400 })
    }
    if (!sessionId || !(await userOwnsAgentSession(sessionId, user.userId))) {
      return NextResponse.json({ error: 'Conversación no encontrada.' }, { status: 404 })
    }

    const form = new URLSearchParams({
      message,
      session_id: sessionId,
      user_id: user.userId,
      stream: 'true'
    })
    const response = await agentOsFetch(`/agents/${YE_AGENT_ID}/runs`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: form.toString(),
      signal: request.signal
    })

    if (!response.ok || !response.body) {
      const detail = await response.text()
      return new Response(detail || JSON.stringify({ error: 'AgentOS no pudo ejecutar el agente.' }), {
        status: response.status || 502,
        headers: { 'Content-Type': response.headers.get('content-type') || 'application/json' }
      })
    }

    return new Response(response.body, {
      status: response.status,
      headers: {
        'Content-Type': response.headers.get('content-type') || 'text/event-stream; charset=utf-8',
        'Cache-Control': 'no-cache, no-transform',
        'X-Accel-Buffering': 'no'
      }
    })
  } catch (error) {
    if (error instanceof Error && error.message === 'UNAUTHENTICATED') {
      return NextResponse.json({ error: 'Inicia sesión para continuar.' }, { status: 401 })
    }
    return NextResponse.json(
      { error: error instanceof Error ? error.message : 'No se pudo conectar con AgentOS.' },
      { status: 503 }
    )
  }
}
