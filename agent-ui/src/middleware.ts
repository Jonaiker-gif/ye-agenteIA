import { NextRequest, NextResponse } from 'next/server'

export function middleware(request: NextRequest) {
  if (!['GET', 'HEAD', 'OPTIONS'].includes(request.method)) {
    const origin = request.headers.get('origin')
    if (origin && new URL(origin).host !== request.headers.get('host')) {
      return NextResponse.json({ error: 'Origen no permitido.' }, { status: 403 })
    }
  }
  return NextResponse.next()
}
export const config = { matcher: '/api/:path*' }
