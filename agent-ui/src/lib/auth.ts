import { cookies } from 'next/headers'

export const AUTH_COOKIE = 'ye_access_token'
export interface AuthUser { username: string; userId: string }

export function supabaseConfig() {
  const url = process.env.SUPABASE_URL
  const key = process.env.SUPABASE_PUBLISHABLE_KEY
  if (!url || !key) throw new Error('Configura SUPABASE_URL y SUPABASE_PUBLISHABLE_KEY.')
  return { url: url.replace(/\/+$/, ''), key }
}

export async function accessToken(): Promise<string | undefined> {
  return (await cookies()).get(AUTH_COOKIE)?.value
}

export async function getAuthUser(): Promise<AuthUser | null> {
  const token = await accessToken()
  if (!token) return null
  const { url, key } = supabaseConfig()
  const response = await fetch(`${url}/auth/v1/user`, {
    headers: { apikey: key, Authorization: `Bearer ${token}` }, cache: 'no-store',
    signal: AbortSignal.timeout(12000)
  })
  if (!response.ok) return null
  const user = await response.json() as { id: string; email?: string }
  return { userId: user.id, username: user.email || 'Usuario' }
}

export const authCookieOptions = {
  httpOnly: true, sameSite: 'lax' as const,
  secure: process.env.NODE_ENV === 'production', path: '/'
}
