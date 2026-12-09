import { NextResponse } from 'next/server'
import { authCookieOptions, createAuthToken, safeTextEqual } from '@/lib/auth'

export async function POST(request: Request) {
  const expectedOrigin = new URL(request.url).origin
  const suppliedOrigin = request.headers.get('origin')
  if (suppliedOrigin && suppliedOrigin !== expectedOrigin) {
    return NextResponse.json({ error: 'Solicitud no válida.' }, { status: 403 })
  }

  const expectedUsername = process.env.APP_LOGIN_USER
  const expectedPassword = process.env.APP_LOGIN_PASSWORD
  if (!expectedUsername || !expectedPassword || !process.env.APP_SESSION_SECRET) {
    return NextResponse.json(
      { error: 'Configura el usuario, la contraseña y el secreto de sesión en agent-ui/.env.local.' },
      { status: 503 }
    )
  }

  try {
    const body = (await request.json()) as { username?: string; password?: string }
    const username = typeof body.username === 'string' ? body.username.trim() : ''
    const password = typeof body.password === 'string' ? body.password : ''
    const validUsername = safeTextEqual(username.toLowerCase(), expectedUsername.trim().toLowerCase())
    const validPassword = safeTextEqual(password, expectedPassword)

    if (!validUsername || !validPassword) {
      return NextResponse.json({ error: 'Usuario o contraseña incorrectos.' }, { status: 401 })
    }

    const response = NextResponse.json({ username: expectedUsername.trim() })
    response.cookies.set('ye_auth', createAuthToken(expectedUsername.trim()), authCookieOptions)
    return response
  } catch {
    return NextResponse.json({ error: 'No se pudo iniciar sesión.' }, { status: 400 })
  }
}
