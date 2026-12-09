import { NextResponse } from 'next/server'
import { getAuthUser } from '@/lib/auth'

export async function GET() {
  const user = await getAuthUser()
  if (!user) return NextResponse.json({ error: 'Inicia sesión para continuar.' }, { status: 401 })
  return NextResponse.json({ username: user.username })
}
