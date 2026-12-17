// Compatibility name for the existing chat routes; upstream is now LangChain/FastAPI.
import { accessToken, getAuthUser, type AuthUser } from '@/lib/auth'
export const YE_AGENT_ID = 'ye'

export function agentOsUrl(path: string): string {
  const base = (process.env.AGENT_API_URL || 'http://127.0.0.1:7777').replace(/\/+$/, '')
  return `${base}${path.startsWith('/') ? path : `/${path}`}`
}

export async function agentOsFetch(path: string, init: RequestInit = {}): Promise<Response> {
  const token = await accessToken()
  if (!token) throw new Error('UNAUTHENTICATED')
  const headers = new Headers(init.headers)
  headers.set('Authorization', `Bearer ${token}`)
  return fetch(agentOsUrl(path), { ...init, headers, cache: 'no-store' })
}

export async function requireAuthUser(): Promise<AuthUser> {
  const user = await getAuthUser()
  if (!user) throw new Error('UNAUTHENTICATED')
  return user
}

export async function userOwnsAgentSession(sessionId: string, userId: string): Promise<boolean> {
  if (!userId) return false
  return (await agentOsFetch(`/sessions/${encodeURIComponent(sessionId)}`)).ok
}

export async function upstreamJson(response: Response): Promise<unknown> {
  try { return await response.json() as unknown }
  catch { return { detail: 'El servicio no devolvió una respuesta válida.' } }
}
