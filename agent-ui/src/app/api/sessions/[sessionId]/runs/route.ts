import { NextResponse } from 'next/server'
import { agentOsFetch, requireAuthUser, upstreamJson, userOwnsAgentSession } from '@/lib/agentos-server'

type RouteContext = { params: Promise<{ sessionId: string }> }

export async function GET(_request: Request, context: RouteContext) {
  try {
    const user = await requireAuthUser()
    const { sessionId } = await context.params
    if (!(await userOwnsAgentSession(sessionId, user.userId))) {
      return NextResponse.json({ error: 'Conversación no encontrada.' }, { status: 404 })
    }
    const params = new URLSearchParams({ type: 'agent', user_id: user.userId })
    const response = await agentOsFetch(
      `/sessions/${encodeURIComponent(sessionId)}/runs?${params.toString()}`
    )
    return NextResponse.json(await upstreamJson(response), { status: response.status })
  } catch (error) {
    if (error instanceof Error && error.message === 'UNAUTHENTICATED') {
      return NextResponse.json({ error: 'Inicia sesión para continuar.' }, { status: 401 })
    }
    return NextResponse.json(
      { error: error instanceof Error ? error.message : 'No se pudo cargar el historial.' },
      { status: 503 }
    )
  }
}
