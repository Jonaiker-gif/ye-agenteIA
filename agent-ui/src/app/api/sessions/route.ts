import { NextResponse } from 'next/server'
import { agentOsFetch, requireAuthUser, upstreamJson, YE_AGENT_ID } from '@/lib/agentos-server'

export async function GET() {
  try {
    const user = await requireAuthUser()
    const params = new URLSearchParams({
      type: 'agent',
      component_id: YE_AGENT_ID,
      user_id: user.userId,
      page: '1',
      limit: '50',
      sort_by: 'updated_at',
      sort_order: 'desc'
    })
    const response = await agentOsFetch(`/sessions?${params.toString()}`)
    return NextResponse.json(await upstreamJson(response), { status: response.status })
  } catch (error) {
    if (error instanceof Error && error.message === 'UNAUTHENTICATED') {
      return NextResponse.json({ error: 'Inicia sesión para continuar.' }, { status: 401 })
    }
    return NextResponse.json(
      { error: error instanceof Error ? error.message : 'No se pudieron cargar las conversaciones.' },
      { status: 503 }
    )
  }
}

export async function POST(request: Request) {
  try {
    const user = await requireAuthUser()
    const body = (await request.json().catch(() => ({}))) as { sessionName?: string }
    const sessionName = typeof body.sessionName === 'string' ? body.sessionName.trim().slice(0, 80) : ''
    const params = new URLSearchParams({ type: 'agent' })
    const response = await agentOsFetch(`/sessions?${params.toString()}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        agent_id: YE_AGENT_ID,
        user_id: user.userId,
        session_name: sessionName || 'Nueva conversación'
      })
    })
    return NextResponse.json(await upstreamJson(response), { status: response.status })
  } catch (error) {
    if (error instanceof Error && error.message === 'UNAUTHENTICATED') {
      return NextResponse.json({ error: 'Inicia sesión para continuar.' }, { status: 401 })
    }
    return NextResponse.json(
      { error: error instanceof Error ? error.message : 'No se pudo crear la conversación.' },
      { status: 503 }
    )
  }
}
