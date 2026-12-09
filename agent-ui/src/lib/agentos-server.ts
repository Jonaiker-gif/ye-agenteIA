import { getAuthUser, type AuthUser } from '@/lib/auth'

export const YE_AGENT_ID = 'ye'

export function agentOsUrl(path: string): string {
  const base = (process.env.AGENTOS_URL || 'http://127.0.0.1:7777').replace(/\/+$/, '')
  return `${base}${path.startsWith('/') ? path : `/${path}`}`
}

export async function agentOsFetch(path: string, init: RequestInit = {}): Promise<Response> {
  const securityKey = process.env.AGENTOS_SECURITY_KEY
  if (!securityKey) {
    throw new Error('Configura AGENTOS_SECURITY_KEY en agent-ui/.env.local.')
  }

  const headers = new Headers(init.headers)
  headers.set('Authorization', `Bearer ${securityKey}`)
  return fetch(agentOsUrl(path), {
    ...init,
    headers,
    cache: 'no-store'
  })
}

export async function requireAuthUser(): Promise<AuthUser> {
  const user = await getAuthUser()
  if (!user) throw new Error('UNAUTHENTICATED')
  return user
}

export async function userOwnsAgentSession(sessionId: string, userId: string): Promise<boolean> {
  const params = new URLSearchParams({ type: 'agent', user_id: userId })
  const response = await agentOsFetch(
    `/sessions/${encodeURIComponent(sessionId)}?${params.toString()}`
  )
  return response.ok
}

export async function upstreamJson(response: Response): Promise<unknown> {
  const text = await response.text()
  if (!text) return {}
  try {
    return JSON.parse(text) as unknown
  } catch {
    return { detail: text.slice(0, 500) }
  }
}
