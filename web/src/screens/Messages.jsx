import { useEffect, useRef, useState } from 'react'
import { useApp, initials } from '../ctx.js'
import { api, get } from '../api.js'

export default function Messages() {
  const { nameOf, desktop, toast, dial } = useApp()
  const [sms, setSms] = useState(null), [err, setErr] = useState(null), [open, setOpen] = useState(null), [q, setQ] = useState('')
  const load = async () => {
    const [i, o] = await Promise.all([get('/api/sms?folder=inbox'), get('/api/sms?folder=sent')])
    if (!i && !o) { setErr('SMS load nahi hue. Doctor chalayein ya phone SMS support nahi karta.'); setSms([]); return }
    setErr(null)
    setSms([...(i || []).map((m) => ({ ...m, num: m.from, dir: 'in' })), ...(o || []).map((m) => ({ ...m, num: m.to, dir: 'out' }))].sort((a, b) => (a.time < b.time ? -1 : 1)))
  }
  useEffect(() => { load() }, [])
  const threads = {}; (sms || []).forEach((m) => (threads[m.num] = m))
  const tl = Object.values(threads).reverse().filter((m) => !q || nameOf(m.num).toLowerCase().includes(q.toLowerCase()) || m.subject.toLowerCase().includes(q.toLowerCase()))
  const list = (
    <div>
      <input className="input search" placeholder="Search ya naya number + Enter" value={q} onChange={(e) => setQ(e.target.value)} onKeyDown={(e) => { if (e.key === 'Enter' && /^[+\d]{4,}$/.test(q)) { setOpen(q); setQ('') } }} />
      <div className="list">
        {sms === null ? <div className="row sub">Loading…</div> : err ? <div className="row sub" style={{ whiteSpace: 'normal' }}>{err}</div> :
          tl.length ? tl.map((m) => (
            <div key={m.num} className="row" onClick={() => setOpen(m.num)} style={open === m.num ? { background: 'var(--surface2)' } : {}}>
              <div className="av">{initials(nameOf(m.num))}</div>
              <div className="main">{nameOf(m.num)}<div className="sub">{m.subject}</div></div>
            </div>)) : <div className="row sub">Koi message nahi</div>}
      </div>
      <button className="btn sec" onClick={load}>Refresh</button>
    </div>
  )
  const chat = open && <Chat num={open} sms={(sms || []).filter((m) => m.num === open)} onClose={() => setOpen(null)} onSent={(t) => setSms((s) => [...s, { num: open, dir: 'out', subject: t, time: 'z' }])} />
  if (desktop) return <div className="screen" style={{ display: 'flex', flexDirection: 'column' }}><div className="title">Messages</div>
    <div className="split" style={{ flex: 1, minHeight: 0 }}><div className="l">{list}</div><div className="r">{chat || <div className="sub" style={{ margin: 'auto' }}>Conversation chunein</div>}</div></div></div>
  return <div className="screen"><div className="title">Messages</div>{list}{chat && <div className="ov page">{chat}</div>}</div>
}

export function Chat({ num, sms, onClose, onSent }) {
  const { nameOf, dial, toast, desktop } = useApp()
  const [t, setT] = useState(''), ref = useRef()
  useEffect(() => { ref.current && (ref.current.scrollTop = 1e9) }, [sms.length, num])
  const send = async () => {
    if (!t) return; const text = t; setT(''); onSent(text)
    const r = await api('/api/sms', 'POST', { number: num, text }); toast(r.ok ? 'Bhej diya ✓' : r.error)
  }
  return (
    <>
      <div className="hdr">{!desktop && <button onClick={onClose}>‹</button>}<span style={{ flex: 1 }}>{nameOf(num)}</span><button onClick={() => dial(num)}>📞</button></div>
      <div className="msgs" ref={ref}>{sms.map((m, i) => <div key={i} className={`bub ${m.dir}`}>{m.subject}</div>)}</div>
      <div className="compose"><input className="input" value={t} onChange={(e) => setT(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && send()} placeholder="Message" /><button onClick={send}>↑</button></div>
    </>
  )
}

export function ChatPage({ num }) {
  const { back } = useApp()
  const [sms, setSms] = useState([])
  useEffect(() => { (async () => {
    const [i, o] = await Promise.all([get('/api/sms?folder=inbox'), get('/api/sms?folder=sent')])
    setSms([...(i || []).filter((m) => m.from === num).map((m) => ({ ...m, dir: 'in' })), ...(o || []).filter((m) => m.to === num).map((m) => ({ ...m, dir: 'out' }))].sort((a, b) => (a.time < b.time ? -1 : 1)))
  })() }, [num])
  return <Chat num={num} sms={sms} onClose={back} onSent={(t) => setSms((s) => [...s, { dir: 'out', subject: t }])} />
}
