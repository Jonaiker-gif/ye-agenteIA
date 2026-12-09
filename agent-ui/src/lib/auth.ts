import { createHash, createHmac, timingSafeEqual } from 'node:crypto'
import { cookies } from 'next/headers'

export const AUTH_COOKIE = 'ye_auth'
const SESSION_TTL_SECONDS = 60 * 60 * 8

export interface AuthUser {
  username: string
  userId: string
}

function sessionSecret(): string {
  const secret = process.env.APP_SESSION_SECRET
  if (!secret || secret.length < 32) {
    throw new Error('APP_SESSION_SECRET debe tener al menos 32 caracteres.')
  }
  return secret
}

function stableUserId(username: string): string {
  return `ye_${createHash('sha256').update(username.trim().toLowerCase()).digest('hex').slice(0, 24)}`
}

function sign(value: string): string {
  return createHmac('sha256', sessionSecret()).update(value).digest('base64url')
}

export function safeTextEqual(left: string, right: string): boolean {
  const leftDigest = createHash('sha256').update(left).digest()
  const rightDigest = createHash('sha256').update(right).digest()
  return timingSafeEqual(leftDigest, rightDigest)
}

export function createAuthToken(username: string): string {
  const payload = Buffer.from(
    JSON.stringify({
      username,
      userId: stableUserId(username),
      expiresAt: Math.floor(Date.now() / 1000) + SESSION_TTL_SECONDS
    })
  ).toString('base64url')

  return `${payload}.${sign(payload)}`
}

function verifyAuthToken(token: string | undefined): AuthUser | null {
  if (!token) return null
  const [payload, suppliedSignature, extra] = token.split('.')
  if (!payload || !suppliedSignature || extra) return null

  try {
    const expected = Buffer.from(sign(payload))
    const supplied = Buffer.from(suppliedSignature)
    if (expected.length !== supplied.length || !timingSafeEqual(expected, supplied)) {
      return null
    }

    const parsed = JSON.parse(Buffer.from(payload, 'base64url').toString('utf8')) as {
      username?: unknown
      userId?: unknown
      expiresAt?: unknown
    }
    if (
      typeof parsed.username !== 'string' ||
      typeof parsed.userId !== 'string' ||
      typeof parsed.expiresAt !== 'number' ||
      parsed.expiresAt <= Math.floor(Date.now() / 1000)
    ) {
      return null
    }
    return { username: parsed.username, userId: parsed.userId }
  } catch {
    return null
  }
}

export async function getAuthUser(): Promise<AuthUser | null> {
  const cookieStore = await cookies()
  try {
    return verifyAuthToken(cookieStore.get(AUTH_COOKIE)?.value)
  } catch {
    return null
  }
}

export const authCookieOptions = {
  httpOnly: true,
  sameSite: 'lax' as const,
  secure: process.env.NODE_ENV === 'production',
  path: '/',
  maxAge: SESSION_TTL_SECONDS
}
