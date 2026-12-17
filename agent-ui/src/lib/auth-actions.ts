import { NextResponse } from 'next/server'
import { AUTH_COOKIE, authCookieOptions, supabaseConfig } from '@/lib/auth'

export async function authenticate(request: Request, signup: boolean) {
  try {
    const body = await request.json() as { username?: string; password?: string }
    const email = typeof body.username === 'string' ? body.username.trim().toLowerCase() : ''
    const password = typeof body.password === 'string' ? body.password : ''
    if (!email.includes('@') || email.length > 254 || password.length < 8 || password.length > 128) {
      return NextResponse.json({ error: 'Usa un correo válido y una contraseña de 8 a 128 caracteres.' }, { status: 400 })
    }
    const { url, key } = supabaseConfig()
    const upstream = await fetch(`${url}/auth/v1/${signup ? 'signup' : 'token?grant_type=password'}`, {
      method: 'POST', headers: { apikey: key, 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password }), cache: 'no-store', signal: AbortSignal.timeout(15000)
    })
    const data = await upstream.json() as { access_token?: string; expires_in?: number; user?: { email?: string }; code?: string; error_code?: string }
    if (!upstream.ok) {
      const code = data.code || data.error_code
      const error = code === 'over_email_send_rate_limit'
        ? 'El servicio de correo alcanzó su límite de confirmaciones. Inténtalo más tarde; repetir el registro ahora no lo resolverá.'
        : code === 'email_address_not_authorized'
          ? 'El envío de confirmaciones a este correo aún no está habilitado. El administrador debe configurar el servicio de correo.'
          : upstream.status === 429
            ? 'Demasiados intentos. Espera unos minutos antes de volver a intentarlo.'
            : signup ? 'No se pudo registrar la cuenta. Revisa el correo y la contraseña o intenta iniciar sesión.'
              : 'Correo o contraseña incorrectos, o correo sin confirmar.'
      return NextResponse.json({ error }, { status: upstream.status === 429 ? 429 : 400 })
    }
    if (!data.access_token) {
      return NextResponse.json({ confirmationRequired: true, message: 'Revisa tu correo y confirma tu cuenta. Después inicia sesión.' })
    }
    const response = NextResponse.json({ username: data.user?.email || email })
    response.cookies.set(AUTH_COOKIE, data.access_token, { ...authCookieOptions, maxAge: data.expires_in || 3600 })
    return response
  } catch {
    return NextResponse.json({ error: 'No se pudo conectar con el servicio de autenticación.' }, { status: 503 })
  }
}
