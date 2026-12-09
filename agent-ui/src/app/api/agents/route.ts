import { NextResponse } from 'next/server'
import { agentOsFetch, requireAuthUser, upstreamJson } from '@/lib/agentos-server'

export async function GET() {
  try {
    await requireAuthUser()
    const response = await agentOsFetch('/agents')
    const body = await upstreamJson(response)
    return NextResponse.json(body, { status: response.status })
  } catch (error) {
    if (error instanceof Error && error.message === 'UNAUTHENTICATED') {
      return NextResponse.json({ error: 'Inicia sesión para continuar.' }, { status: 401 })
    }
    return NextResponse.json(
      { error: error instanceof Error ? error.message : 'No se pudo consultar Agno.' },
      { status: 503 }
    )
  }
}
