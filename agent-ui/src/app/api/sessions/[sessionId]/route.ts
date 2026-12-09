import { NextResponse } from 'next/server'
import {
  agentOsFetch,
  requireAuthUser,
  upstreamJson,
  userOwnsAgentSession
} from '@/lib/agentos-server'

type RouteContext = { params: Promise<{ sessionId: string }> }

export async function PATCH(request: Request, context: RouteContext) {
  try {
    const user = await requireAuthUser()
    const { sessionId } = await context.params
    if (!(await userOwnsAgentSession(sessionId, user.userId))) {
      return NextResponse.json({ error: 'Conversación no encontrada.' }, { status: 404 })
    }
    const body = (await request.json().catch(() => ({}))) as { sessionName?: string }
    const sessionName = typeof body.sessionName === 'string' ? body.sessionName.trim().slice(0, 80) : ''
    if (!sessionName) return NextResponse.json({ error: 'Escribe un nombre.' }, { status: 400 })

    const params = new URLSearchParams({ type: 'agent', user_id: user.userId })
    const response = await agentOsFetch(
      `/sessions/${encodeURIComponent(sessionId)}?${params.toString()}`,
      {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ session_name: sessionName })
      }
    )
    return NextResponse.json(await upstreamJson(response), { status: response.status })
  } catch (error) {
    if (error instanceof Error && error.message === 'UNAUTHENTICATED') {
      return NextResponse.json({ error: 'Inicia sesión para continuar.' }, { status: 401 })
    }
    return NextResponse.json(
      { error: error instanceof Error ? error.message : 'No se pudo renombrar la conversación.' },
      { status: 503 }
    )
  }
}

export async function DELETE(_request: Request, context: RouteContext) {
  try {
    const user = await requireAuthUser()
    const { sessionId } = await context.params
    if (!(await userOwnsAgentSession(sessionId, user.userId))) {
      return NextResponse.json({ error: 'Conversación no encontrada.' }, { status: 404 })
    }
    const params = new URLSearchParams({ type: 'agent', user_id: user.userId })
    const response = await agentOsFetch(
      `/sessions/${encodeURIComponent(sessionId)}?${params.toString()}`,
      { method: 'DELETE' }
    )
    if (!response.ok) {
      return NextResponse.json(await upstreamJson(response), { status: response.status })
    }
    return NextResponse.json({ ok: true })
  } catch (error) {
    if (error instanceof Error && error.message === 'UNAUTHENTICATED') {
      return NextResponse.json({ error: 'Inicia sesión para continuar.' }, { status: 401 })
    }
    return NextResponse.json(
      { error: error instanceof Error ? error.message : 'No se pudo eliminar la conversación.' },
      { status: 503 }
    )
  }
}
