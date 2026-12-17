export const dynamic = 'force-dynamic'

export async function GET() {
  try {
    const base = process.env.AGENT_API_URL || 'http://127.0.0.1:7777'
    const upstream = await fetch(`${base}/health`, { cache: 'no-store', signal: AbortSignal.timeout(5000) })
    if (!upstream.ok) throw new Error('Unavailable')
    return Response.json({ status: 'ok' })
  } catch {
    return Response.json({ status: 'unavailable' }, { status: 503 })
  }
}
