import { NextResponse } from 'next/server'
import { AUTH_COOKIE, accessToken, authCookieOptions, supabaseConfig } from '@/lib/auth'

export async function POST() {
  try {
    const token = await accessToken()
    if (token) {
      const { url, key } = supabaseConfig()
      await fetch(`${url}/auth/v1/logout?scope=local`, {
        method: 'POST', headers: { apikey: key, Authorization: `Bearer ${token}` },
        signal: AbortSignal.timeout(10000)
      })
    }
  } catch { /* Always clear this browser's cookie. */ }
  const response = NextResponse.json({ ok: true })
  response.cookies.set(AUTH_COOKIE, '', { ...authCookieOptions, maxAge: 0 })
  return response
}
