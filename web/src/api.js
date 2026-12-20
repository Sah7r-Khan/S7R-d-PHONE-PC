// API helpers + realtime (Server-Sent Events) hook
import { useEffect, useRef } from 'react'

export async function api(url, method = 'GET', body) {
  try {
    const r = await fetch(url, {
      method,
      headers: body !== undefined ? { 'Content-Type': 'application/json' } : undefined,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    })
    const j = await r.json()
    return j
  } catch (e) {
    return { ok: false, error: 'App backend se rabta nahi' }
  }
}

export async function get(url) {
  const r = await api(url)
  return r.ok ? r.data : null
}

/** Realtime stream. handlers = { status(data), sms(evt), otp(evt), notify(evt), history(evt) } */
export function useEvents(handlers) {
  const ref = useRef(handlers)
  ref.current = handlers
  useEffect(() => {
    let es, pollT, closed = false
    const start = () => {
      es = new EventSource('/api/events')
      ;['status', 'sms', 'otp', 'notify', 'history'].forEach((t) =>
        es.addEventListener(t, (e) => {
          try { ref.current[t]?.(JSON.parse(e.data)) } catch {}
        }),
      )
      es.onerror = () => {
        // fallback: polling jab tak stream wapas na aaye
        if (!pollT && !closed) pollT = setInterval(async () => {
          const d = await get('/api/status'); if (d) ref.current.status?.(d)
        }, 1500)
      }
      es.onopen = () => { clearInterval(pollT); pollT = null }
    }
    start()
    return () => { closed = true; es?.close(); clearInterval(pollT) }
  }, [])
}
